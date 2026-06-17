# -*- coding: utf-8 -*-
"""
家电能效标签缺陷检测
功能1:单张图片上传检测
功能2:批量图片检测
功能3:摄像头实时检测
"""
from ultralytics import YOLO
import cv2
import matplotlib.pyplot as plt
import os
import torch
import warnings
import tkinter as tk
from tkinter import filedialog

warnings.filterwarnings("ignore")
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

MODEL_PATH = r"D:\Desktop\1111\测试\best.pt"      # 模型路径
TEST_IMAGE_DIR = r"D:\Desktop\1111\模型训练\data\images\val"    # 测试图片路径
OUTPUT_DIR = r"D:\Desktop\1111\测试\检测结果"  # 检测结果保存路径

CONF_THRESHOLD = 0.25
IOU_THRESHOLD = 0.45
DEVICE = 0 if torch.cuda.is_available() else 'cpu'
SUPPORTED_FORMATS = ('.jpg', '.jpeg', '.png', '.bmp', '.tif')

# ====================== 1. 单张图片上传检测 ======================
def detect_single_image():
    print("\n=====================================")
    print("🖼️  单张图片缺陷检测")
    print("请在弹出的窗口中选择一张图片...")
    print("=====================================\n")

    root = tk.Tk()
    root.withdraw()
    image_path = filedialog.askopenfilename(
        title="选择要检测的图片",
        filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.tif")]
    )

    if not image_path:
        print("❌ 未选择图片！")
        return

    if not os.path.exists(MODEL_PATH):
        print(f"❌ 模型不存在：{MODEL_PATH}")
        return
    model = YOLO(MODEL_PATH)
    print("✅ 模型加载成功，开始检测...")

    results = model(
        source=image_path,
        conf=CONF_THRESHOLD,
        iou=IOU_THRESHOLD,
        device=DEVICE,
        verbose=True
    )
    result = results[0]

    print(f"\n📌 检测到目标数量：{len(result.boxes)}")
    for box in result.boxes:
        print(f"  类别ID：{int(box.cls[0])}，置信度：{float(box.conf[0]):.4f}")

    # ✅ 修复：正确参数名 labels=True
    annotated_img = result.plot(labels=True, conf=True, line_width=2)

    defect_count = len(result.boxes)
    print(f"\n📊 检测完成！缺陷数量：{defect_count}")
    if defect_count > 0:
        for box_idx, box in enumerate(result.boxes):
            cls_id = int(box.cls[0])
            cls_name = model.names[cls_id]
            conf_score = round(float(box.conf[0]), 4)
            print(f"  目标{box_idx+1}：{cls_name} | 置信度：{conf_score}")
    else:
        print("  📌 未检测到目标！")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save_name = os.path.basename(image_path)
    save_path = os.path.join(OUTPUT_DIR, f"单张检测_{save_name}")
    cv2.imwrite(save_path, annotated_img)
    print(f"💾 结果已保存：{save_path}")

    cv2.imshow("单张图片检测结果", annotated_img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

# ====================== 2. 批量图片检测 ======================
def detect_defects_in_batch():
    if not os.path.exists(MODEL_PATH):
        print(f"❌ 错误：模型文件不存在！路径：{MODEL_PATH}")
        return
    if not os.path.exists(TEST_IMAGE_DIR):
        print(f"❌ 错误：图片文件夹不存在！路径：{TEST_IMAGE_DIR}")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("🔄 正在加载缺陷检测模型...")
    model = YOLO(MODEL_PATH)
    print(f"✅ 模型加载成功！使用设备：{DEVICE}")

    image_files = [
        f for f in os.listdir(TEST_IMAGE_DIR)
        if f.lower().endswith(SUPPORTED_FORMATS)
    ]
    if not image_files:
        print(f"❌ 错误：{TEST_IMAGE_DIR} 下未找到支持的图片文件！")
        return
    print(f"\n📸 共发现 {len(image_files)} 张待检测图片，开始批量检测...")

    total_detected = 0
    for idx, image_name in enumerate(image_files, 1):
        image_path = os.path.join(TEST_IMAGE_DIR, image_name)
        print(f"\n========== 检测进度：{idx}/{len(image_files)} ==========")
        print(f"正在检测：{image_name}")

        results = model(
            source=image_path,
            conf=CONF_THRESHOLD,
            iou=IOU_THRESHOLD,
            device=DEVICE,
            verbose=False
        )
        result = results[0]

        defect_count = len(result.boxes)
        print(f"图片尺寸：{result.orig_shape[0]} × {result.orig_shape[1]}")
        print(f"检测到目标数量：{defect_count}")

        if defect_count > 0:
            total_detected += 1
            for box_idx, box in enumerate(result.boxes):
                cls_id = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf_score = round(float(box.conf[0]), 4)
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                print(f"  目标{box_idx+1}：{cls_name} | 置信度：{conf_score}")

        # ✅ 修复：正确参数
        annotated_image = result.plot(labels=True, conf=True, line_width=2)
        save_path = os.path.join(OUTPUT_DIR, f"批量检测_{image_name}")
        cv2.imwrite(save_path, annotated_image)
        print(f"💾 结果已保存：{save_path}")

    print("\n========== 📊 批量检测完成 ==========")
    print(f"总检测图片数：{len(image_files)}")
    print(f"检测到目标的图片数：{total_detected}")
    print(f"所有结果已保存至：{OUTPUT_DIR}")

# ====================== 3. 摄像头实时检测 ======================
def detect_realtime_camera():
    print("\n=====================================")
    print("📹 启动摄像头实时缺陷检测")
    print("按 Q 键退出实时检测")
    print("=====================================\n")

    if not os.path.exists(MODEL_PATH):
        print(f"❌ 模型不存在：{MODEL_PATH}")
        return
    model = YOLO(MODEL_PATH)
    print("✅ 模型加载成功，正在打开摄像头...")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ 无法打开摄像头！")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ 读取摄像头失败")
            break

        results = model(
            source=frame,
            conf=CONF_THRESHOLD,
            iou=IOU_THRESHOLD,
            device=DEVICE,
            verbose=False
        )

        # ✅ 修复：正确参数
        annotated_frame = results[0].plot(labels=True, conf=True, line_width=2)
        cv2.imshow("家电能效标签缺陷检测 - 实时画面", annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n👋 已退出实时检测")
            break

    cap.release()
    cv2.destroyAllWindows()

# ====================== 运行入口 ======================
if __name__ == "__main__":
    print("=" * 50)
    print("        家电能效标签缺陷检测系统")
    print("=" * 50)
    print("1 - 单张图片上传检测")
    print("2 - 批量图片检测")
    print("3 - 摄像头实时检测")
    choice = input("\n请输入功能编号：")

    if choice == "1":
        detect_single_image()
    elif choice == "2":
        detect_defects_in_batch()
    elif choice == "3":
        detect_realtime_camera()
    else:
        print("❌ 输入错误，请重新运行！")
