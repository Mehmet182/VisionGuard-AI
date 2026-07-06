import streamlit as st
from ultralytics import YOLO


@st.cache_resource
def load_yolo_model():
    """YOLO modelini yükler ve Streamlit hafızasında tutar."""
    return YOLO('model/yolo26n.pt')


def process_frame(model, frame):
    """
    Kareyi YOLO modeline sokar, kutuları çizer ve tespit edilen nesneleri döndürür.
    """
    results = model(frame, stream=True)
    detected_objects = set()
    annotated_frame = frame.copy()

    for r in results:
        annotated_frame = r.plot()  # Nesne kutularını çiz

        # Tespit edilen nesnelerin isimlerini kümeye ekle
        for box in r.boxes:
            cls_id = int(box.cls[0])
            detected_objects.add(model.names[cls_id])

    return annotated_frame, detected_objects