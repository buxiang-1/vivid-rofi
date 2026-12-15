
`launcher.py` starts Rofi drun with the local style_1 layout. Its transparent overlay
sits above an input-transparent live background on the Wayland top layer.
The background covers the whole menu interior (1190 x 620) with a soft
gradient for the app names; neither its colours nor blur affect other windows.
The Vivid desktop must already be running. Only local GET /api/state is used.
The helper opens a second display-v1 consumer on an existing display key,
matching the desktop ID, resolution, scale and monitor index; no control
requests. Vivid may temporarily list the selected display twice in its WebUI.
The producer does not have an observer-only role. Close Rofi before changing
monitor settings. When Vivid is off, plain-launcher uses the stock HyDE application finder and theme. If a live stream stops, the menu stays transparent. The live
area is a centered crop, not a recording of any windows. The launcher does not
capture the screen. Only manual test scripts compare pixels from the menu.
