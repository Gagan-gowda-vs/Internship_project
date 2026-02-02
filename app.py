import os
import io
import tempfile
import sys
from typing import Dict, Tuple

import streamlit as st
import numpy as np
import cv2

# Allow imports from src/
sys.path.append("src")
from detection import YOLODetector
from signal_controller import AdaptiveSignalController

st.set_page_config(page_title="Smart Traffic Signal - 4-Way Analyzer", layout="wide")
st.title("Smart Traffic Signal - 4-Way Analyzer")
st.caption("Upload four short traffic clips or single-frame images for North/South/East/West. We detect vehicles, preview boxes, and suggest green times.")

# Default settings (no UI controls)
conf = 0.25
min_green = 10
max_green = 60
base_green = 15
device = "mps"

# Uploaders
cols = st.columns(4)
labels = ["North", "South", "East", "West"]
uploads: Dict[str, io.BytesIO] = {}
for i, lab in enumerate(labels):
	with cols[i]:
		uploads[lab] = st.file_uploader(f"{lab} video/image", type=["mp4", "mov", "avi", "mkv", "jpg", "jpeg", "png"], key=f"u_{lab}")

process = st.button("Process")

@st.cache_resource(show_spinner=False)
def get_detector(weights_path: str = "models/yolov8n.pt", device_str: str = ""):
	return YOLODetector(weights_path=weights_path, device=device_str)


def read_first_frame(file_bytes: bytes) -> np.ndarray | None:
	"""Return first frame from video or the decoded image if it's an image."""
	# Try as image first
	img_array = np.frombuffer(file_bytes, dtype=np.uint8)
	img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
	if img is not None:
		return img
	# Fallback: write to temp file and read first frame as video
	with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
		tmp.write(file_bytes)
		tmp_path = tmp.name
	cap = cv2.VideoCapture(tmp_path)
	ok, frame = cap.read()
	cap.release()
	os.unlink(tmp_path)
	if not ok:
		return None
	return frame


def compute_green_times(counts_per_lane: Dict[str, Dict[str, int]], min_g: int, max_g: int, base_g: int) -> Dict[str, int]:
    controller = AdaptiveSignalController(min_green=min_g, max_green=max_g, base_green=base_g)
    # use the same green computation per lane
    greens = {}
    for lane, type_counts in counts_per_lane.items():
        # type_counts is a dict like {'car': 5, 'truck': 1}
        # Use a temporary method or directly access internal logic. 
        # Since we modified _compute_green to be public-ish or used by start_phase, 
        # let's just make sure we can access it using a dummy density dict.
        greens[lane] = controller._compute_green(type_counts)
    return greens

if process:
	st.write("Processing...")
	detector = get_detector(device_str=device)
	
	# Store detailed counts: { "North": {"car": 2, "bus": 1}, ... }
	vehicle_type_counts: Dict[str, Dict[str, int]] = {lab: {} for lab in labels}
	previews: Dict[str, np.ndarray] = {}

	for lab in labels:
		file = uploads[lab]
		if file is None:
			continue
		data = file.read()
		frame = read_first_frame(data)
		if frame is None:
			st.warning(f"{lab}: Could not read frame.")
			continue
		# run detection
		detections = detector.detect(frame, conf=conf)
		
		# Aggregate counts by label
		counts = {}
		for d in detections:
			lbl = d["label"]
			counts[lbl] = counts.get(lbl, 0) + 1
		vehicle_type_counts[lab] = counts
		
		preview = detector.draw_detections(frame.copy(), detections)
		previews[lab] = cv2.cvtColor(preview, cv2.COLOR_BGR2RGB)

	greens = compute_green_times(vehicle_type_counts, min_green, max_green, base_green)
	
	# Calculate total vehicles for display
	total_vehicles = {lab: sum(c.values()) for lab, c in vehicle_type_counts.items()}

	# Show results grid
	st.subheader("Results")
	grid = st.columns(4)
	for i, lab in enumerate(labels):
		with grid[i]:
			st.metric(f"{lab} vehicles", total_vehicles.get(lab, 0))
			st.metric(f"{lab} green (s)", greens.get(lab, 0))
			if lab in previews:
				st.image(previews[lab], caption=f"{lab} preview", use_column_width=True)

	# Summary table
	st.write("\n")
	st.dataframe({
		"Direction": labels,
		"Vehicles": [total_vehicles.get(l, 0) for l in labels],
		"Green (s)": [greens.get(l, 0) for l in labels],
	})

	# Optimal Green Times Summary
	st.markdown("---")
	st.subheader("🚦 Optimal Green Times Summary")
	
	if total_vehicles:
		priority_direction = max(
			total_vehicles.keys(),
			key=lambda k: (greens.get(k, 0), total_vehicles.get(k, 0)) # Priority by Green Time first
		)
		priority_vehicles = total_vehicles.get(priority_direction, 0)
		priority_green = greens.get(priority_direction, 0)
	else:
		priority_direction = "None"
		priority_vehicles = 0
		priority_green = 0
	
	st.success(f"**Priority Direction:** {priority_direction} ({priority_vehicles} vehicles, {priority_green}s green time)")
	
	for direction in labels:
		count = total_vehicles.get(direction, 0)
		time = greens.get(direction, 0)
		# Detailed breakdown string
		breakdown = ", ".join([f"{v} {k}s" for k, v in vehicle_type_counts.get(direction, {}).items()])
		if not breakdown:
			breakdown = "no vehicles"
			
		if count > 0:
			st.write(f"• **{direction}:** {time} seconds ({breakdown})")
		else:
			st.write(f"• **{direction}:** {time} seconds (no vehicles detected)")

else:
	st.info("Upload up to four clips or images and click Process.")
