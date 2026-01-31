import tensorflow as tf
from tensorflow.keras import layers, models
import numpy as np
import cv2
import os

class StegoCNN:
    def __init__(self, input_shape=(32, 32, 3)):
        self.input_shape = input_shape
        self.model = self.build_model()

    def build_model(self):
        """Builds a simple CNN for Steganalysis/LSB patterns."""
        model = models.Sequential([
            layers.Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=self.input_shape),
            layers.MaxPooling2D((2, 2)),
            layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
            layers.MaxPooling2D((2, 2)),
            layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
            layers.Flatten(),
            layers.Dense(64, activation='relu'),
            layers.Dense(1, activation='sigmoid') # 0 = Natural, 1 = Altered/Stego
        ])
        
        model.compile(optimizer='adam',
                      loss='binary_crossentropy',
                      metrics=['accuracy'])
        return model

    def train_on_video(self, video_path, epochs=1, steps=100):
        """
        Generates synthetic training data from video and trains the model.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print("Error: Could not open video.")
            return

        print(f"Training CNN on {video_path}...")
        
        # Simple generator approach
        frames = []
        while len(frames) < 100: # Limit frames for quick training demo
            ret, frame = cap.read()
            if not ret: break
            frames.append(frame)
        cap.release()

        if not frames: 
            return

        # Prepare dataset
        X = []
        y = []
        
        patch_size = self.input_shape[0]
        
        for _ in range(steps):
            frame = frames[np.random.randint(0, len(frames))]
            h, w, _ = frame.shape
            if h < patch_size or w < patch_size: continue
            
            x = np.random.randint(0, w - patch_size)
            y_coord = np.random.randint(0, h - patch_size) # rename to avoid confusion with label y
            
            patch = frame[y_coord:y_coord+patch_size, x:x+patch_size]
            
            # 50% chance to be modified (Stego)
            label = 0
            if np.random.random() > 0.5:
                # Modify LSBs of the patch to simulate steganography
                noise = np.random.randint(0, 2, patch.shape, dtype=np.uint8)
                patch = patch & 0xFE | noise # Randomize LSB
                label = 1
            
            X.append(patch / 255.0)
            y.append(label)
            
        X = np.array(X)
        y = np.array(y)
        
        self.model.fit(X, y, epochs=epochs, batch_size=32, verbose=1)
        print("Training complete.")

    def predict_patch_suitability(self, patch):
        """
        Predicts if a patch is suitable for embedding.
        If the model can easily distinguish it as 'Modified' (high score) when we extract it,
        maybe it's NOT suitable?
        Actually, we want to embed in regions where the model predicts 'Natural' (0) even after modification?
        
        For this implementation: We use the model to find 'complex' regions.
        Complex regions are harder to classify as 'Altered' because they naturally look noisy.
        So we return (1 - probability_of_stego) as suitability? 
        Or just use the model as a steganalysis tool.
        """
        patch_norm = np.expand_dims(patch / 255.0, axis=0)
        prob = self.model.predict(patch_norm, verbose=0)[0][0]
        return prob

    def get_adaptive_map(self, frame):
        """
        Returns a boolean mask of safe embedding locations.
        For demonstration, we use a stride behavior or just block processing.
        """
        h, w, _ = frame.shape
        patch_size = self.input_shape[0]
        embedding_map = np.zeros((h, w), dtype=np.uint8)
        
        # This is computationally expensive (predicting every patch), so we step
        step = patch_size 
        
        patches = []
        coords = []
        
        for y in range(0, h - patch_size + 1, step):
            for x in range(0, w - patch_size + 1, step):
                patch = frame[y:y+patch_size, x:x+patch_size]
                patches.append(patch / 255.0)
                coords.append((x, y))
                
        if not patches: return embedding_map
        
        patches_np = np.array(patches)
        probs = self.model.predict(patches_np, verbose=0)
        
        for i, (x, y) in enumerate(coords):
            # If the model thinks the original patch looks 'clean' (low stego prob),
            # it might be a smooth region which is BAD for steganography (easy to detect).
            # If the model thinks it looks 'noisy/stego' (high prob) naturally, 
            # maybe it's a good place to hide? 
            # This is counter-intuitive for a generic classifier, but specific for 'Stego vs Natural'.
            # A 'Stego' classifier is trained to detect LSB noise.
            # We wanna hide where noise is ALREADY high (Textured).
            
            # Let's say: High Prob = Looks like noise/stego. Low Prob = Looks smooth/natural.
            # We embed in areas that ALREADY look like noise (High Prob), so adding more noise isn't suspicious?
            # Or we try to trick the model.
            
            # Let's use a simpler logic for this MVP:
            # We prefer high texture. We assume our model learns to detect noise.
            # Actually, standard logic: Embed in high-frequency areas.
            
            # Heuristic: If probability of 'Artificial Noise' is LOW, it's smooth. Visual artifacts will be seen.
            # If it's HIGH (naturally noisy), artifacts are hidden.
            # Note: My training logic makes 'Stego' = 'Random Noise LSB'.
            # So if a natural patch predicts as 'Stego' (High Prob), it means it's naturally noisy.
            # Thus, we embed where prob is HIGH.
             
            if probs[i] > 0.5: 
                embedding_map[y:y+patch_size, x:x+patch_size] = 1
                
        return embedding_map
