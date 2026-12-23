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

# %%
import tqdm
import pathlib
import h5py
import numpy as np
import matplotlib.pyplot as plt
import sys

# %%
# !ls x_rot_processed/

# %% [markdown]
# # TODO
#
# * Computer: ncs-lin-0
# * Video script generating .raw files
# * Plot coordinates to detect outliers
# * Generate videos with masks
# * Talk to Luca about reading files in DVGUI
# * Convert aedat4 to evt in a separate format

# %%
data = pathlib.Path("/mnt/disk2/tracking/basic_shapes/square/affine/")
# data = pathlib.Path("x_rot_processed/frames.h5")

# %%
d = h5py.File(data)

# %%
d.keys()

# %%
d["square"][0]

# %%
plt.plot(d["square"][:,0])

# %%
d["frames"]

# %%
frames = d["frames"]
frames

# %%
lower = 0b11111111
def decode_frames(frames):
    output = np.empty((2, frames.shape[0], frames.shape[1]), dtype="<u1")
    output[0] = frames & lower
    output[1] = frames >> 8
    return output.transpose(1, 0, 2).reshape(-1, 2, 720, 1280).transpose(0, 1, 3, 2)

decoded = decode_frames(frames[:1000])

# %%
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
from IPython.display import HTML

# %%
plt.plot(decoded.sum(1).sum(1).sum(1)[1:])

# %%
DEG_TO_RAD = np.pi / 180
CAMERA_VERTICAL_FOV = (53.0 * DEG_TO_RAD)
CAMERA_HORIZONTAL_FOV = (96 * DEG_TO_RAD)
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

def position_to_pixel(pos):
    out = np.zeros(2,)
    out[0] = WINDOW_WIDTH - (np.arctan2(pos[0], -pos[2]) / (CAMERA_HORIZONTAL_FOV / 2) * WINDOW_WIDTH + WINDOW_WIDTH / 2)
    out[1] = (np.arctan2(pos[1], -pos[2]) / (CAMERA_VERTICAL_FOV / 2) * WINDOW_HEIGHT + WINDOW_HEIGHT / 2)
    return out

def position_to_rel(pos):
    out = position_to_pixel(pos) / np.array([640, 360])
    return out - 1

def draw_coo(t, ax):
    co = position_to_pixel(t)
    print(t, co)
    c = plt.Circle(co, 20, color="r", alpha=0.2)
    ax.add_artist(c)

p = position_to_rel(d["square"][100])
# print(p, (p + np.array([1, -1])) * np.array([640, -320]))
f, a = plt.subplots()
draw_coo(d["square"][500], a)
plt.imshow((decoded[500][0] + decoded[501][0]).T, cmap="gray_r")

# %%
f, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6))

c1, = a1.plot(*position_to_pixel(d["square"][0]), marker="o", alpha=0.4, color="r")
c2, = a2.plot(*position_to_pixel(d["square"][0]), marker="o", alpha=0.4, color="r")
x, y = decoded[1]
i1 = a1.imshow(x.T, cmap="gray", vmin=0, vmax=3)
i2 = a2.imshow(y.T, cmap="gray", vmin=0, vmax=3)

def update(index):
    global x, y
    x1, y1 = decoded[index + 1]
    x = x * 0.8 + x1
    y = y * 0.8 + y1
    i1.set_data(x.T)
    i2.set_data(y.T)
    cs = position_to_pixel(d["square"][index])
    c1.set_data([cs[0]], [cs[1]])
    c2.set_data([cs[0]], [cs[1]])
    return a1, a2
# an = animation.FuncAnimation(fig=f, func=update, frames=tqdm.tqdm(range(len(decoded) - 1), file=sys.stdout, position=0), interval=30)
an = animation.FuncAnimation(fig=f, func=update, frames=tqdm.tqdm(range(100), file=sys.stdout, position=0), interval=30)
HTML(an.to_html5_video())

# %%
an.save(filename="sample.mp4", writer="ffmpeg")

# %%
print(1)
