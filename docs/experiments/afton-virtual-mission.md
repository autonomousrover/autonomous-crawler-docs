# Afton first virtual mission

The user selected Mapillary images395156489439573 through158824346750002 in southern Afton State Park, Minnesota, as the first virtual trail. This request comes from Codex thread01a233ac-f6f0-75f1-935d-8eadbaa5a88f on2026-12-02 America/Chicago.

The mission assumes a continuously awake Raspberry Pi, ideal GNSS/GLONASS position, perfect cloud connectivity and ideal power. Telemetry, wake cycles, power budgeting and ML navigation evaluation are excluded. Original-width photos remain local by explicit user choice; public pages contain attributed downsampled renditions.

| Phase | Inspectable output | Result |
| --- | --- | --- |
|030|[Source route](../../engineering/afton/route.html)|122 consecutive images, every2seconds, original GPS metadata and per-image attribution|
|031|[Terrain and QGIS](../../engineering/afton/terrain.html)|187.5m DNR centerline,33.9m ascent,0.5m bare-earth terrain; portable9-layer QGIS project|
|032|[COLMAP attempt](../../engineering/afton/reconstruction.html)|Two disconnected sparse fragments,9/122images,234points; no full-route photo surface|
|033|[Camera processing](../../engineering/afton/camera.html)|1024RGB,640RGB and320grayscale presets for all122photos; viewpoint preserved|
|034|[Rover replay](../../engineering/afton/mission.html)|Full current native CAD payload,terrain-following kinematics,third-person and modeled camera views|

The actual image positions differ from the viewport coordinates in the supplied URLs. Photo GPS has no supplied survey accuracy and differs from the DNR centerline by up to8.64m. The lidar survey is May2022 and photography September2022. The route is a mapped/sampled scenario, not a current surveyed rover path.

The scene uses measured broad terrain from Minnesota's DEM. The COLMAP components are shown separately in arbitrary units. Resizing the source photography cannot lower the viewpoint, and the rendered camera view does not invent hidden photographic surfaces. Roots, foliage,traction,steering and dynamic contact are not validated by this ideal kinematic replay.

Every phase has an experimental notebook, exact producing versions, hashed artifacts, a result figure and an actual browser screenshot in the [research graph](../../history/graph.html).
