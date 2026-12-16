import os
import sys
import glob
import cv2
import pandas as pd
import numpy as np

# ==========================================
# config
# ==========================================

PATCH_SIZE = 9
GALLERY_COLS = 10

VIEW_W = 1400
VIEW_H = 1000

# ==========================================
# globals
# ==========================================

gallery_page = 0

gallery_img = None
gallery_df = None
index_df = None

gallery_files = []

selected_info = None
selected_img = None

scale = 1.0

offset_x = 0
offset_y = 0

dragging = False
drag_start_x = 0
drag_start_y = 0

gallery_patch_pixels = None

# ==========================================
# load
# ==========================================

if len(sys.argv) < 2:

    print(
        "python gallery_browser.py gallery_dir"
    )

    sys.exit(0)

gallery_dir = sys.argv[1]

csv_path = os.path.join(
    gallery_dir,
    "gallery_index.csv"
)

index_df = pd.read_csv(
    csv_path
)

gallery_files = sorted(
    glob.glob(
        os.path.join(
            gallery_dir,
            "gallery_*.png"
        )
    )
)

if len(gallery_files) == 0:

    raise RuntimeError(
        "gallery images not found"
    )

# ==========================================
# gallery page
# ==========================================

def load_gallery(page):

    global gallery_img
    global gallery_df
    global gallery_patch_pixels

    path = gallery_files[page]

    gallery_img = cv2.imread(path)

    gallery_df = index_df[
        index_df["gallery_page"]
        == page
    ]

    gallery_patch_pixels = (
        gallery_img.shape[1]
        // GALLERY_COLS
    )

    print(
        f"load {os.path.basename(path)}"
    )

# ==========================================
# source view
# ==========================================

def build_source_view():

    global selected_img

    if selected_img is None:

        return np.zeros(
            (VIEW_H, VIEW_W, 3),
            np.uint8
        )

    h, w = selected_img.shape[:2]

    scaled = cv2.resize(
        selected_img,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_LINEAR
    )

    sh, sw = scaled.shape[:2]

    ox = int(offset_x)
    oy = int(offset_y)

    ox = max(
        0,
        min(
            ox,
            max(0, sw - VIEW_W)
        )
    )

    oy = max(
        0,
        min(
            oy,
            max(0, sh - VIEW_H)
        )
    )

    view = scaled[
        oy:oy + VIEW_H,
        ox:ox + VIEW_W
    ]

    vh, vw = view.shape[:2]

    if vh < VIEW_H or vw < VIEW_W:

        canvas = np.zeros(
            (
                VIEW_H,
                VIEW_W,
                3
            ),
            np.uint8
        )

        canvas[:vh, :vw] = view

        view = canvas

    return view

# ==========================================
# center current patch
# ==========================================

def center_current_patch():

    global offset_x
    global offset_y

    if selected_info is None:
        return

    row = int(
        selected_info["row"]
    )

    col = int(
        selected_info["col"]
    )

    patch_pixels = (
        PATCH_SIZE * 8
    )

    cx = (
        col * PATCH_SIZE
        + patch_pixels // 2
    )

    cy = (
        row * PATCH_SIZE
        + patch_pixels // 2
    )

    offset_x = (
        cx * scale
        - VIEW_W // 2
    )

    offset_y = (
        cy * scale
        - VIEW_H // 2
    )

# ==========================================
# render
# ==========================================

def render():

    src_view = build_source_view()

    gh, gw = gallery_img.shape[:2]
    sh, sw = src_view.shape[:2]

    h = max(
        gh,
        sh
    )

    left = gallery_img

    if gh < h:

        pad = np.zeros(
            (
                h - gh,
                gw,
                3
            ),
            np.uint8
        )

        left = np.vstack(
            [left, pad]
        )

    if sh < h:

        pad = np.zeros(
            (
                h - sh,
                sw,
                3
            ),
            np.uint8
        )

        src_view = np.vstack(
            [src_view, pad]
        )

    canvas = np.hstack(
        [
            left,
            src_view
        ]
    )

    cv2.imshow(
        "GalleryBrowser",
        canvas
    )

# ==========================================
# load patch
# ==========================================

def open_patch(info):

    global selected_info
    global selected_img
    global scale

    selected_info = info

    img_path = info[
        "img_path"
    ]

    img = cv2.imread(
        img_path
    )

    if img is None:

        print(
            "load img failed"
        )

        return

    row = int(info["row"])
    col = int(info["col"])

    patch_pixels = (
        PATCH_SIZE * 8
    )

    x0 = col * PATCH_SIZE
    y0 = row * PATCH_SIZE

    x1 = x0 + patch_pixels
    y1 = y0 + patch_pixels

    cv2.rectangle(
        img,
        (x0, y0),
        (x1, y1),
        (0, 0, 255),
        3
    )

    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2

    cv2.drawMarker(
        img,
        (cx, cy),
        (0, 255, 255),
        cv2.MARKER_CROSS,
        60,
        3
    )

    txt = (
        f"{info['img_name']} "
        f" sim={info['similarity']:.4f} "
        f" label={info['label']}"
    )

    cv2.putText(
        img,
        txt,
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0,255,0),
        2
    )

    selected_img = img

    scale = 1.0

    center_current_patch()

    render()

# ==========================================
# gallery click
# ==========================================

def click_gallery(x, y):

    col_id = (
        x //
        gallery_patch_pixels
    )

    row_id = (
        y //
        gallery_patch_pixels
    )

    hit = gallery_df[
        (gallery_df["grid_row"] == row_id)
        &
        (gallery_df["grid_col"] == col_id)
    ]

    if len(hit) == 0:
        return

    info = hit.iloc[0]

    open_patch(info)

# ==========================================
# mouse
# ==========================================

def on_mouse(
        event,
        x,
        y,
        flags,
        param):

    global dragging
    global drag_start_x
    global drag_start_y

    global offset_x
    global offset_y

    gallery_w = (
        gallery_img.shape[1]
    )

    if event == cv2.EVENT_LBUTTONDOWN:

        if x < gallery_w:

            click_gallery(
                x,
                y
            )

        else:

            dragging = True

            drag_start_x = x
            drag_start_y = y

    elif event == cv2.EVENT_LBUTTONUP:

        dragging = False

    elif event == cv2.EVENT_MOUSEMOVE:

        if dragging:

            dx = x - drag_start_x
            dy = y - drag_start_y

            offset_x -= dx
            offset_y -= dy

            drag_start_x = x
            drag_start_y = y

            render()

    elif event == cv2.EVENT_MOUSEWHEEL:

        global scale

        old_scale = scale

        if flags > 0:

            scale *= 1.2

        else:

            scale /= 1.2

        scale = np.clip(
            scale,
            0.1,
            20.0
        )

        center_current_patch()

        if abs(
            scale - old_scale
        ) > 1e-6:

            render()

# ==========================================
# main
# ==========================================

load_gallery(
    gallery_page
)

cv2.namedWindow(
    "GalleryBrowser",
    cv2.WINDOW_NORMAL
)

cv2.resizeWindow(
    "GalleryBrowser",
    2200,
    1200
)

cv2.setMouseCallback(
    "GalleryBrowser",
    on_mouse
)

render()

print()
print("================================")
print("Left Click Patch : Open")
print("Mouse Wheel      : Zoom")
print("Drag Right View  : Pan")
print("Left Arrow       : Prev Page")
print("Right Arrow      : Next Page")
print("Home             : Center Patch")
print("ESC              : Exit")
print("================================")

while True:

    key = cv2.waitKeyEx(20)

    if key == 27:
        break

    # left
    elif key == 2424832:

        gallery_page -= 1

        if gallery_page < 0:
            gallery_page = 0

        load_gallery(
            gallery_page
        )

        render()

    # right
    elif key == 2555904:

        gallery_page += 1

        gallery_page = min(
            gallery_page,
            len(gallery_files)-1
        )

        load_gallery(
            gallery_page
        )

        render()

    # home
    elif key == 2359296:

        center_current_patch()

        render()

cv2.destroyAllWindows()