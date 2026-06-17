from ultralytics import YOLO
import torch

# ====================== 核心配置 ======================
DATA_YAML_PATH ="./data/data.yaml" # 数据集路径
TRAIN_PROJECT ="defect_train"   # 训练项目名称
MODEL_NAME ="defect_model"      # 模型名称
BEST_MODEL_PATH =r"./runs/detect/defect_train/defect_model/weights/best.pt" # 最佳模型路径
DEVICE = 0 if torch.cuda.is_available() else 'cpu' # 训练设备

# ====================== 训练函数 ======================
def train_yolo_defect(): # 训练YOLO模型
    model = YOLO('yolov8n.pt')

    results = model.train(
        data=DATA_YAML_PATH,
        epochs=500,      # 训练轮数
        batch=8,       # 批大小
        imgsz=640,      # 图像大小
        device=DEVICE,  # 训练设备
        lr0=0.01,       # 学习率
        weight_decay=0.0005,  # 权重衰减
        patience=35,   # 训练提前停止阈值  占训练轮数的3%-5%
        save=True,   # 保存模型
        project=TRAIN_PROJECT,  # 训练项目
        name=MODEL_NAME,  # 模型名称
        exist_ok=True,    # 如果存在则覆盖
        workers=4,      # 工作线程数
        cache=False,    # 缓存数据
        amp=True,     # 混合精度训练
        rect=True,    # 检测框
        seed=42,      # 随机种子
        plots=True,   # 绘制图表
        augment = True, # 开启数据增强，适配长轮数训练
        lrf = 0.001,  # 降低学习率衰减，适配500轮收敛
        warmup_epochs = 5  # 延长热身轮数，避免初始震荡
    )

    val_results = model.val(device=DEVICE, workers=8)
    print(f"\n✅ 训练完成！验证集mAP50: {val_results.box.map50:.4f}")
    return model

# ====================== 运行 ======================
if __name__ == "__main__":
    train_yolo_defect()