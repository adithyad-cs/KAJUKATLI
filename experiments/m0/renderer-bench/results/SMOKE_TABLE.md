| Run | Engine | Mode | Grid (voxels) | Data gen ms | Upload+first frame ms | Mean frame ms | p95 ms | JS heap MB | Extra |
|---|---|---|---|---|---|---|---|---|---|
| smoke | vtk.js | mip | 64×64×32 (131,072) | 20.1 | 103.3 | 20.68 | 21.3 | 9.6 |  |
| smoke | vtk.js | slices | 64×64×32 (131,072) | 18.4 | 51.1 | 5.68 | 5.9 | 10.6 |  |
| smoke | vtk.js | marching | 64×64×32 (131,072) | 18.5 | 96.4 | 17.64 | 17.9 | 13.6 | MC extract 36.3 ms, 14548 tris |
| smoke | vtk.js | clip | 64×64×32 (131,072) | 28.4 | 96.8 | 16.92 | 17.9 | 11 |  |
| smoke | vtk.js | pick | 64×64×32 (131,072) | 19.3 | 347 | 17.72 | 18.3 | 19.1 | pick mean 1.3 ms / p95 3.9 ms (200 picks) |
| smoke | three | slices | 64×64×32 (131,072) | 19.4 | 41.2 | 2.26 | 2.5 | 5.6 |  |
| smoke | three | iso | 64×64×32 (131,072) | 25.1 | 103.6 | 41.46 | 44.6 | 6.2 |  |
| smoke | three | pick | 64×64×32 (131,072) | 23.3 | 52.6 | 3.8 | 3.8 | 6.2 | pick mean 0.07 ms / p95 0.2 ms (200 picks) |
