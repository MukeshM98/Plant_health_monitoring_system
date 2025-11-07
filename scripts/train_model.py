"""Training script for plant disease classification model."""
import os
import sys
import json
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms, models
from PIL import Image
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class PlantDataset(Dataset):
    """Plant disease dataset."""
    def __init__(self, data_dir, transform=None):
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.samples = []
        
        # Load samples (assuming structure: data_dir/class_name/*.jpg)
        if self.data_dir.exists():
            for class_dir in self.data_dir.iterdir():
                if class_dir.is_dir():
                    class_name = class_dir.name
                    for img_file in class_dir.glob('*.jpg'):
                        self.samples.append((str(img_file), class_name))
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        img_path, label = self.samples[idx]
        img = Image.open(img_path).convert('RGB')
        
        if self.transform:
            img = self.transform(img)
        
        return img, label


class PlantModel(nn.Module):
    """Plant disease classification model."""
    def __init__(self, num_classes=10):
        super().__init__()
        # Use ResNet-18 as backbone
        self.backbone = models.resnet18(pretrained=True)
        self.backbone.fc = nn.Linear(self.backbone.fc.in_features, num_classes)
    
    def forward(self, x):
        return self.backbone(x)


def train_model(data_dir, model_save_path, labelmap_path, epochs=20, batch_size=32, lr=0.001):
    """Train the plant disease model."""
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Load labelmap
    with open(labelmap_path, 'r') as f:
        labelmap = json.load(f)
    
    num_classes = len(labelmap)
    class_to_idx = {v: int(k) for k, v in labelmap.items()}
    
    # Data transforms
    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomRotation(15),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    # Create datasets
    train_dataset = PlantDataset(data_dir / 'train', transform=train_transform)
    val_dataset = PlantDataset(data_dir / 'val', transform=val_transform)
    
    if len(train_dataset) == 0:
        print("Warning: No training data found. Using dummy data for demonstration.")
        # Create dummy dataset
        class DummyDataset(Dataset):
            def __len__(self): return 100
            def __getitem__(self, idx):
                img = torch.randn(3, 224, 224)
                label = idx % num_classes
                return img, label
        
        train_dataset = DummyDataset()
        val_dataset = DummyDataset()
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=2)
    
    # Create model
    model = PlantModel(num_classes=num_classes).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=3)
    
    # Training loop
    best_val_acc = 0.0
    
    for epoch in range(epochs):
        # Train
        model.train()
        train_loss = 0.0
        for batch_idx, (data, labels) in enumerate(train_loader):
            if isinstance(labels, list):
                # Convert labels to indices
                labels = torch.tensor([class_to_idx.get(l, 0) for l in labels])
            
            data, labels = data.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(data)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
        
        # Validate
        model.eval()
        val_loss = 0.0
        correct = 0
        total = 0
        
        with torch.no_grad():
            for data, labels in val_loader:
                if isinstance(labels, list):
                    labels = torch.tensor([class_to_idx.get(l, 0) for l in labels])
                
                data, labels = data.to(device), labels.to(device)
                outputs = model(data)
                loss = criterion(outputs, labels)
                val_loss += loss.item()
                
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()
        
        val_acc = 100 * correct / total
        scheduler.step(val_loss)
        
        print(f"Epoch {epoch+1}/{epochs}: Train Loss: {train_loss/len(train_loader):.4f}, "
              f"Val Loss: {val_loss/len(val_loader):.4f}, Val Acc: {val_acc:.2f}%")
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), model_save_path)
            print(f"Saved best model with accuracy: {val_acc:.2f}%")
    
    print(f"Training complete! Best validation accuracy: {best_val_acc:.2f}%")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Train plant disease model')
    parser.add_argument('--data-dir', type=str, default='data/raw', help='Dataset directory')
    parser.add_argument('--model-path', type=str, default='models/plant_model.pt', help='Model save path')
    parser.add_argument('--labelmap-path', type=str, default='models/labelmap.json', help='Labelmap path')
    parser.add_argument('--epochs', type=int, default=20, help='Number of epochs')
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=0.001, help='Learning rate')
    
    args = parser.parse_args()
    
    # Ensure directories exist
    os.makedirs(os.path.dirname(args.model_path), exist_ok=True)
    
    train_model(
        Path(args.data_dir),
        args.model_path,
        args.labelmap_path,
        args.epochs,
        args.batch_size,
        args.lr
    )

