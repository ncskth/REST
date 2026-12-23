This repository contains files related to an event-based tracking dataset.

See [recorder](./recorder/readme.md) for the data capture pipeline.

## Dataset content

- [x] Raw binary recordings (not published)
- [x] Events in AEDAT4 files
- [x] Coordinates in JSON files
- [x] HDF5 files with frames and coordinates with 1ms precision
- [ ] Masks and bounding boxes for all recordings (postprocess.py)
- [ ] Outlier-cleaned pose trajectories (outlier_remove.py)

## Dataset structure
For each shape/tool for each transformation and for each recording we generate three files
1. `.hdf5` file **without timestamps**, containing the following keys
    * `coordinates` (as positions and quaternion in camera coordinates): $N \times (X, Y, Z, Q_X, Q_Y, Q_Z, Q_W)$
    * `indices`: $N \times (Polarity, X, Y)$
    * `values`: $N \times Count$
2. `events.aedat4`: [AEDAT4](https://docs.inivation.com/software/software-advanced-usage/file-formats/aedat-4.0.html) formatted events (**with timestamps**)
3. `coordinates.json`: JSON object with name(s) of shapes/tools, mapping to a list of 8-tuples: $(Timestamp, X, Y, Z, Q_X, Q_Y, Q_Z, Q_W)$
    * Timestamps in the coordinate files are synchronized with the timestamps in the `events.aedat4` file.

## Objects

**Basic shapes:** triangle, circle, square, blob
**Tools:** hammer, pliers, saw, screwdriver, wrench

**Motion categories:** translation, rotation, scale, shear, skew, affine, and combined (translate_shear, scale_shear, rotate_shear, scale_rotate_shear)

> **Note on naming:** The "skew" and pure "shear" categories for planar shapes are physically out-of-plane rotation (foreshortening) under perspective projection, not true 2D shear. Genuine image-plane shear emerges in the combined categories where in-plane rotation and out-of-plane tilt compose. See session notes for the full analysis.

## Pytorch dataloader contents

- Events files + index files (millisecond index)
  - Ideally: load as sparse tensor and unpack on device
- Labels @ 1kHz
  - Frames with masks (basic shapes)
  - Bounding box (basic shapes and tools)
  - Transformation parameters as quaternions
  - Position as x,y,z

## TODO

### Data processing
- [ ] Run `postprocess.py` on all tool recordings to generate `mask.h5` and `bbox.h5`
- [ ] Run `outlier_remove.py` across the dataset to clean pose trajectories
- [ ] Investigate and re-process the one file with `[error] Start time is different` (saw/skew/2024_05_05_22_23_51)
- [ ] Update category names or document the shear vs. foreshortening distinction

### PyTorch dataloader & benchmarks
- [ ] Define a PyTorch `Dataset`/`DataLoader` for the HDF5 sparse event frames + poses
- [ ] Decide on distribution: bundle with this repo or contribute to [Tonic](https://github.com/neuromorphs/tonic)
- [ ] Implement baseline neural network models for shape/tool classification
- [ ] Run comparison experiments and document results

### Server & hosting
- [ ] Set up a local server machine to host dataset files
- [ ] Define access mechanism (HTTP, rsync, etc.)
- [ ] Write download instructions

### Paper
- [ ] Motivate the problem from a geometry/symmetry point of view
- [ ] Create dataset visualizations (event frames, pose trajectories, transformation examples)
- [ ] Present neural network benchmark results
- [ ] Relate to existing event-based datasets and tracking methods
- [ ] Document the per-frame homography decomposition as ground-truth transformation labels

### Future work (optional)
- [ ] Per-frame homography decomposition (rotation, scale, shear, projective) as ground-truth labels
- [ ] 3D mesh models for non-planar tools (hammer, pliers) to replace flat polygon approximation
