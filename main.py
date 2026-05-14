import cv2
import os
import threading
from collections import deque
from datetime import datetime
import customtkinter as ctk
from PIL import Image

# =========================
# CONFIG
# =========================
BUFFER_SECONDS = 30
FPS = 20
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# =========================
# TKINTER
# =========================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.geometry("1000x900")
app.title("Replay System MVP")

scrollable_frame = ctk.CTkScrollableFrame(app)
scrollable_frame.pack(fill="both", expand=True)

# =========================
# CAMERA CLASS
# =========================
class CameraManager:

    def __init__(self, camera_id, camera_index):

        self.camera_id = camera_id
        self.camera_index = camera_index

        self.save_folder = f"replays/{camera_id}"
        os.makedirs(self.save_folder, exist_ok=True)

        self.cap = cv2.VideoCapture(camera_index)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, FPS)

        self.frame_buffer = deque(maxlen=BUFFER_SECONDS * FPS)

        self.current_frame = None
        self.running = True

        # =========================
        # UI
        # =========================
        self.frame = ctk.CTkFrame(scrollable_frame)
        self.frame.pack(pady=20, padx=20, fill="x")

        self.title = ctk.CTkLabel(
            self.frame,
            text=f"{camera_id} ● ONLINE",
            font=("Arial", 24)
        )
        self.title.pack(pady=10)

        self.video_label = ctk.CTkLabel(self.frame, text="")
        self.video_label.pack()

        self.status_label = ctk.CTkLabel(
            self.frame,
            text="Sistema iniciado",
            font=("Arial", 16)
        )
        self.status_label.pack(pady=10)

        self.save_button = ctk.CTkButton(
            self.frame,
            text=f"Salvar Replay {camera_id}",
            command=lambda: threading.Thread(
                target=self.save_replay
            ).start(),
            width=300,
            height=50,
            font=("Arial", 18)
        )

        self.save_button.pack(pady=10)

        # =========================
        # THREAD
        # =========================
        self.capture_thread = threading.Thread(
            target=self.capture_frames
        )

        self.capture_thread.daemon = True
        self.capture_thread.start()

        self.update_ui()

    # =========================
    # CAPTURE
    # =========================
    def capture_frames(self):

        while self.running:

            ret, frame = self.cap.read()

            if not ret:
                continue

            frame = cv2.resize(
                frame,
                (FRAME_WIDTH, FRAME_HEIGHT)
            )

            self.frame_buffer.append(frame.copy())

            self.current_frame = frame

    # =========================
    # SAVE REPLAY
    # =========================
    def save_replay(self):

        if len(self.frame_buffer) == 0:
            self.status_label.configure(text="Buffer vazio")
            return

        timestamp = datetime.now().strftime(
            "%Y_%m_%d_%H_%M_%S"
        )

        filename = (
            f"{self.save_folder}/"
            f"replay_{timestamp}.mp4"
        )

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")

        out = cv2.VideoWriter(
            filename,
            fourcc,
            FPS,
            (FRAME_WIDTH, FRAME_HEIGHT)
        )

        buffer_copy = list(self.frame_buffer)

        for frame in buffer_copy:
            out.write(frame)

        out.release()

        self.status_label.configure(
            text=f"Replay salvo: replay_{timestamp}.mp4"
        )

    # =========================
    # UI UPDATE
    # =========================
    def update_ui(self):

        if self.current_frame is not None:

            rgb_frame = cv2.cvtColor(
                self.current_frame,
                cv2.COLOR_BGR2RGB
            )

            image = Image.fromarray(rgb_frame)

            ctk_image = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=(800, 450)
            )

            self.video_label.configure(image=ctk_image)
            self.video_label.image = ctk_image

        app.after(30, self.update_ui)

    # =========================
    # CLOSE
    # =========================
    def close(self):

        self.running = False
        self.cap.release()

# =========================
# CAMERAS
# =========================
cam_01 = CameraManager("CAM_01", 0)
cam_02 = CameraManager("CAM_02", 1)

# =========================
# CLOSE APP
# =========================
def on_close():

    cam_01.close()
    cam_02.close()

    app.destroy()

app.protocol("WM_DELETE_WINDOW", on_close)

# =========================
# START
# =========================
app.mainloop()