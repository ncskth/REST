# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.8
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Inspect Recording with Faery
#
# Using Faery to extract frames from aedat4 event data

# %%
import faery
import json
import torch
import matplotlib.pyplot as plt
import numpy as np
import tqdm
import math
import scipy
import cv2

# %%
recording_dir = "/mnt/raid0b/debug/tools/hammer/affine/2024_05_05_21_58_18_hammer_passive_affine_left_processed"
events_file = f"{recording_dir}/events.aedat4"
positions_file = f"{recording_dir}/positions.json"

# %%
# !ls -lh {recording_dir}

# %% [markdown]
# # Load positions data

# %%
with open(positions_file) as f:
    positions_data = json.load(f)

# Extract hammer poses
hammer_poses = positions_data["data"]["hammer"]
print(f"Number of poses: {len(hammer_poses)}")
print(f"First pose: {hammer_poses[0]}")

# %%
# Convert poses to numpy array format: [px, py, x, y, z, qw, qx, qy, qz]
poses = np.array([
    [p["px"], p["py"], p["x"], p["y"], p["z"], p["qw"], p["qx"], p["qy"], p["qz"]]
    for p in hammer_poses
], dtype=np.float32)

# Get timestamps in microseconds
timestamps = np.array([p["t"] for p in hammer_poses])

print(f"Poses shape: {poses.shape}")
print(f"Time range: {timestamps[0]/1e6:.2f}s - {timestamps[-1]/1e6:.2f}s")

# %% [markdown]
# # Extract frames using Faery

# %%
# Create a frame stream from the aedat4 file using faery
# Regularize at 1000 Hz (1ms per frame) to match pose timestamps
frame_stream = (
    faery.events_stream_from_file(events_file)
    .regularize(frequency_hz=1000.0)
    .render(decay="exponential", tau="00:00:00.050000")
)

# %%
# Collect frames into a list (for a subset to avoid memory issues)
frames = []
frame_times = []

max_frames = 5000  # Limit number of frames to load

for i, (t, frame) in enumerate(tqdm.tqdm(frame_stream, desc="Loading frames")):
    if i >= max_frames:
        break
    frames.append(frame)
    frame_times.append(t)

frames = np.stack(frames)
frame_times = np.array(frame_times)

print(f"Loaded {len(frames)} frames")
print(f"Frame shape: {frames[0].shape}")
print(f"Time range: {frame_times[0]/1e6:.2f}s - {frame_times[-1]/1e6:.2f}s")

# %%
# Display a sample frame
sample_idx = len(frames) // 2
plt.figure(figsize=(12, 7))
plt.imshow(frames[sample_idx])
plt.title(f"Frame {sample_idx} at t={frame_times[sample_idx]/1e6:.3f}s")
plt.show()

# %% [markdown]
# # Define hammer polygon

# %%
# Hammer polygon definition
offset_x = -0
offset_z = 0.014
hammer_total_width = 0.1
hammer_thinnering = 0.002
hammer_dip_right = 0.03
hammer_front_length = 0.02
hammer_back_length = 0.05
hammer_front_thickness = 0.024
hammer_stem_thickness = 0.013
hammer_stem_length = 0.097
hammer_spike_thing_down = 0.011

hammer_polygon = np.array([
    [offset_x, 0, offset_z],
    [offset_x + hammer_dip_right, 0, offset_z],
    [offset_x + hammer_dip_right, 0, offset_z - hammer_thinnering],
    [offset_x + hammer_dip_right + hammer_front_length, 0, offset_z - hammer_thinnering],
    [offset_x + hammer_dip_right + hammer_front_length, 0, offset_z - hammer_thinnering - hammer_front_thickness],
    [offset_x + hammer_stem_thickness / 2, 0, offset_z - hammer_thinnering - hammer_front_thickness],
    [offset_x + hammer_stem_thickness / 2, 0, offset_z - hammer_thinnering - hammer_front_thickness - hammer_stem_length],
    [offset_x - hammer_stem_thickness / 2, 0, offset_z - hammer_thinnering - hammer_front_thickness - hammer_stem_length],
    [offset_x - hammer_stem_thickness / 2, 0, offset_z - hammer_thinnering - hammer_front_thickness],
    [offset_x - hammer_stem_thickness / 2 - hammer_back_length, 0, offset_z - hammer_thinnering - hammer_front_thickness - hammer_spike_thing_down],
    [offset_x, 0, offset_z],
])

# %% [markdown]
# # Camera projection functions

# %%
camera_matrix = np.array([
    [1700.74372, 0, 650.172869],
    [0, 1700.74372, 285.398327],
    [0, 0, 1]
])
vec = np.array([0, 0, 0], dtype=np.float32)
distortion_coeff = np.array([0, 0, 0, 0, 0], dtype=np.float32)


# %%
def positions_to_pixels(positions):
    positions = positions.copy()
    positions[:, 1:3] = -positions[:, 1:3]
    pixels, _ = cv2.projectPoints(positions, vec, vec, camera_matrix, distortion_coeff)
    return pixels


def draw_polygon(points, pose):
    """Transform polygon points using pose and project to pixels."""
    (px, py, x, y, z, qw, qx, qy, qz) = pose

    object_q = scipy.spatial.transform.Rotation.from_quat([qx, qy, qz, qw])
    points = object_q.apply(points)
    points = points + np.array([x, y, z])
    pixels = positions_to_pixels(points)
    return pixels


# %%
def draw_frame(frame, pose, polygon):
    """Display a frame with the projected polygon overlay."""
    f, a = plt.subplots(1, 1, figsize=(12, 7))
    a.imshow(frame)
    
    # Draw pose center marker
    plt.scatter([pose[0]], [pose[1]], marker="+", color="white", s=100)
    
    # Draw projected center
    center = draw_polygon(np.array([[0, 0, 0]]), pose).reshape(-1, 2)
    plt.scatter([center[0, 0]], [center[0, 1]], marker="x", color="red", s=100)
    
    # Draw polygon
    pixels = draw_polygon(polygon, pose).reshape(-1, 2)
    plt_polygon = plt.Polygon(pixels, color="#ffffff50", fill=True)
    a.add_patch(plt_polygon)
    
    return f, a


# %% [markdown]
# # Visualize frames with pose overlay

# %%
def find_pose_for_time(t, timestamps, poses):
    """Find the pose closest to the given timestamp."""
    idx = np.searchsorted(timestamps, t)
    idx = min(idx, len(poses) - 1)
    return poses[idx], idx


# %%
# Visualize a single frame with pose overlay
frame_idx = 1000
t = frame_times[frame_idx]
pose, pose_idx = find_pose_for_time(t, timestamps, poses)

print(f"Frame {frame_idx} at t={t/1e6:.3f}s")
print(f"Matched pose {pose_idx} at t={timestamps[pose_idx]/1e6:.3f}s")
print(f"Pose: px={pose[0]:.1f}, py={pose[1]:.1f}")

draw_frame(frames[frame_idx], pose, hammer_polygon)
plt.title(f"Frame {frame_idx} with hammer overlay")
plt.show()

# %%
# Visualize multiple frames
for frame_idx in range(0, len(frames), len(frames) // 5):
    t = frame_times[frame_idx]
    pose, pose_idx = find_pose_for_time(t, timestamps, poses)
    
    draw_frame(frames[frame_idx], pose, hammer_polygon)
    plt.title(f"Frame {frame_idx} at t={t/1e6:.3f}s")
    plt.show()

# %% [markdown]
# # Export video with Faery

# %%
# Export a video directly using Faery
output_video = f"{recording_dir}/faery_preview.mp4"

(
    faery.events_stream_from_file(events_file)
    .time_slice(start="00:00:10.000000", end="00:00:20.000000")  # First 10 seconds of data
    .regularize(frequency_hz=30.0)
    .render(decay="exponential", tau="00:00:00.050000")
    .to_file(output_video)
)

print(f"Video saved to {output_video}")

# %%
from IPython.display import Video
Video(output_video)
