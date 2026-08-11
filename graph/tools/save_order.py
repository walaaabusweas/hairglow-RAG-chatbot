import json
import os


def save_order_to_file(order_data, file_path="orders.json"):
    """
    Append a new order to the orders.json file.
    """
    # إذا الملف مش موجود، أنشئه كمصفوفة فارغة
    if not os.path.exists(file_path):
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=4)

    # اقرأ الطلبات الحالية
    with open(file_path, "r", encoding="utf-8") as f:
        orders = json.load(f)

    # أضف الطلب الجديد
    orders.append(order_data)

    # احفظ التغييرات
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=4)