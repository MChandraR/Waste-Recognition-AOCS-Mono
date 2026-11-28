import os

from torchvision import datasets, transforms
from torch.utils.data import DataLoader

def dataset_loader(data_dir, batch_size=32, img_size = 224,  shuffle=True, num_workers=2, mode="test"):
    # Implementasi logika untuk memuat dataset
    # Misalnya, membaca file CSV, mengunduh dari sumber eksternal, dll.
    mean = [0.485, 0.456, 0.406]
    std = [0.229, 0.224, 0.225]

    data_transforms = {
        "train" : transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.CenterCrop((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std)
        ]),
        "test" : transforms.Compose([
            transforms.Resize(img_size),
            transforms.CenterCrop(img_size),
            transforms.ToTensor(),  
            transforms.Normalize(mean=mean, std=std)
        ])
    }

    image_datasets = {
        x : datasets.ImageFolder(os.path.join(data_dir, x), transform=data_transforms[x])
        for x in ["test", "train"]
    }

    dataloaders = {
        x : DataLoader(image_datasets[x], batch_size=batch_size, shuffle=shuffle, num_workers=num_workers)
        for x in ["test", "train"]
    }

    class_names = image_datasets["test"].classes

    print(f"✅ Dataset loaded from {data_dir} with classes: {class_names} count {len(image_datasets)}") 
    return dataloaders, class_names