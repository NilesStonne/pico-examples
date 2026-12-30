import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os
import cv2 # pip install opencv-python
import threading # Import the threading module

class ImageCropperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Image/Video/GIF Cropper and RGB565 Exporter")
        self.root.geometry("1200x800") # Set initial window size

        self.original_image = None # Stores the initial PIL Image for single image mode
        self.video_frames = []     # List of PIL Image objects for video frames (or GIF frames)
        self.current_frame_index = -1 # Current frame index if video/GIF is loaded

        self.transformed_image = None # PIL Image object representing the current image/frame being displayed
        self.display_image_tk = None  # ImageTk for display on canvas

        self.zoom_scale = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.selection_rect = {'x': 0, 'y': 0, 'width': 0, 'height': 0, 'aspectRatio': 'none'}
        self.selected_image_data = None # PIL Image object of the 128x64/64x128 selection

        self.is_panning = False
        self.last_mouse_x = 0
        self.last_mouse_y = 0

        self.is_drawing_new_selection = False
        self.new_selection_start_x = 0
        self.new_selection_start_y = 0

        self.is_dragging_existing_selection = False
        self.initial_selection_mouse_offset_x = 0
        self.initial_selection_mouse_offset_y = 0

        self.is_resizing = False
        self.active_handle = None # 'tl', 'tr', 'bl', 'br'
        self.fixed_point_x = 0
        self.fixed_point_y = 0

        self.is_sequence_loaded = False # True if video or GIF is loaded
        self.media_file_name = "media" # Used for export filename suggestion

        # Variables for start/end frames
        self.start_frame_var = tk.StringVar(value="1")
        self.end_frame_var = tk.StringVar(value="0") # Will be updated to total frames on load

        # Variable for output resolution
        # Added "Square (256x64)" option
        self.output_resolution_options = ["128x64", "256x64", "64x128", "128x128", "Square (256x64)"]
        self.output_resolution_var = tk.StringVar(value=self.output_resolution_options[0]) # Default to 128x64

        self.create_widgets()
        self.reset_view_and_selection() # Initial state

    def create_widgets(self):
        # --- Control Frame ---
        control_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        tk.Button(control_frame, text="Select Image/Video/GIF", command=self.load_media,
                  font=("Inter", 10), bg="#3b82f6", fg="white", activebackground="#2563eb", activeforeground="white", relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=5, pady=5)
        
        self.export_button = tk.Button(control_frame, text="Export Selected Area (RGB565)", command=self.export_rgb565, state=tk.DISABLED,
                                       font=("Inter", 10), bg="#10b981", fg="white", activebackground="#059669", activeforeground="white", relief=tk.RAISED, bd=2)
        self.export_button.pack(side=tk.LEFT, padx=5, pady=5)

        # --- Transformation Buttons ---
        transform_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        transform_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        self.flip_h_button = tk.Button(transform_frame, text="Flip Horizontal", command=self.flip_horizontal, state=tk.DISABLED,
                                      font=("Inter", 10), bg="#6b7280", fg="white", activebackground="#4b5563", activeforeground="white", relief=tk.RAISED, bd=2)
        self.flip_h_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.flip_v_button = tk.Button(transform_frame, text="Flip Vertical", command=self.flip_vertical, state=tk.DISABLED,
                                      font=("Inter", 10), bg="#6b7280", fg="white", activebackground="#4b5563", activeforeground="white", relief=tk.RAISED, bd=2)
        self.flip_v_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.rotate_button = tk.Button(transform_frame, text="Rotate 90° Clockwise", command=self.rotate_clockwise, state=tk.DISABLED,
                                      font=("Inter", 10), bg="#6b7280", fg="white", activebackground="#4b5563", activeforeground="white", relief=tk.RAISED, bd=2)
        self.rotate_button.pack(side=tk.LEFT, padx=5, pady=5)

        # --- Sequence Navigation Controls (Video/GIF) ---
        sequence_nav_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        sequence_nav_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        self.prev_frame_button = tk.Button(sequence_nav_frame, text="<< Prev Frame", command=self.prev_frame, state=tk.DISABLED,
                                           font=("Inter", 10), bg="#4a4a4a", fg="white", activebackground="#3a3a3a", activeforeground="white", relief=tk.RAISED, bd=2)
        self.prev_frame_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.frame_label = tk.Label(sequence_nav_frame, text="Frame: -/-", font=("Inter", 10, "bold"), bg="#e0e0e0")
        self.frame_label.pack(side=tk.LEFT, padx=10, pady=5)

        self.next_frame_button = tk.Button(sequence_nav_frame, text="Next Frame >>", command=self.next_frame, state=tk.DISABLED,
                                           font=("Inter", 10), bg="#4a4a4a", fg="white", activebackground="#3a3a3a", activeforeground="white", relief=tk.RAISED, bd=2)
        self.next_frame_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.frame_slider = ttk.Scale(sequence_nav_frame, from_=0, to=0, orient=tk.HORIZONTAL, command=self.on_frame_slider_change, state=tk.DISABLED)
        self.frame_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=5)

        # --- Frame Export Range Controls ---
        frame_range_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        frame_range_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        tk.Label(frame_range_frame, text="Export Frames From:", font=("Inter", 10), bg="#e0e0e0").pack(side=tk.LEFT, padx=5)
        self.start_frame_entry = tk.Entry(frame_range_frame, textvariable=self.start_frame_var, width=5, font=("Inter", 10))
        self.start_frame_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frame_range_frame, text="To:", font=("Inter", 10), bg="#e0e0e0").pack(side=tk.LEFT, padx=5)
        self.end_frame_entry = tk.Entry(frame_range_frame, textvariable=self.end_frame_var, width=5, font=("Inter", 10))
        self.end_frame_entry.pack(side=tk.LEFT, padx=2)

        # --- Output Resolution Control ---
        resolution_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        resolution_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        tk.Label(resolution_frame, text="Output Resolution:", font=("Inter", 10), bg="#e0e0e0").pack(side=tk.LEFT, padx=5)
        self.resolution_combobox = ttk.Combobox(resolution_frame, textvariable=self.output_resolution_var,
                                                values=self.output_resolution_options, state="readonly", font=("Inter", 10), width=15) # Increased width
        self.resolution_combobox.pack(side=tk.LEFT, padx=5)
        self.resolution_combobox.bind("<<ComboboxSelected>>", self.on_resolution_change)


        # --- Progress Indicator Frame ---
        self.progress_frame = tk.Frame(self.root, bd=2, relief=tk.FLAT, padx=10, pady=5, bg="#e0e0e0")
        self.progress_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        self.progress_frame.pack_forget() # Hide initially

        self.progress_label = tk.Label(self.progress_frame, text="Processing: 0/0 frames", font=("Inter", 9), bg="#e0e0e0")
        self.progress_label.pack(side=tk.LEFT, padx=5, pady=2)

        self.progress_bar = ttk.Progressbar(self.progress_frame, orient="horizontal", length=300, mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=2)


        # --- Main Canvas and Previews Frame ---
        main_content_frame = tk.Frame(self.root, bg="#f3f4f6")
        main_content_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=10)
        main_content_frame.grid_rowconfigure(0, weight=1)
        main_content_frame.grid_columnconfigure(0, weight=3) # Main canvas takes 3/4 width
        main_content_frame.grid_columnconfigure(1, weight=1) # Previews take 1/4 width

        # Main Canvas
        self.main_canvas = tk.Canvas(main_content_frame, bg="white", bd=2, relief=tk.SUNKEN)
        self.main_canvas.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Bind events for main canvas
        self.main_canvas.bind("<ButtonPress-1>", self.on_mouse_down) # Left click for selection/drag/resize
        self.main_canvas.bind("<ButtonPress-3>", self.on_mouse_down) # Right click for pan
        self.main_canvas.bind("<B1-Motion>", self.on_mouse_move) # Left drag
        self.main_canvas.bind("<B3-Motion>", self.on_mouse_move) # Right drag
        self.main_canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.main_canvas.bind("<ButtonRelease-3>", self.on_mouse_up)
        self.main_canvas.bind("<MouseWheel>", self.on_mouse_wheel) # For Windows/macOS
        self.main_canvas.bind("<Button-4>", self.on_mouse_wheel) # For Linux (scroll up)
        self.main_canvas.bind("<Button-5>", self.on_mouse_wheel) # For Linux (scroll down)

        # Selection rectangle and handles (drawn on canvas)
        self.selection_id = None
        self.handle_ids = {}

        # Previews Frame
        preview_frame = tk.Frame(main_content_frame, bg="#f3f4f6")
        preview_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        preview_frame.grid_rowconfigure(0, weight=1)
        preview_frame.grid_rowconfigure(1, weight=1)

        # 1x Preview
        preview1x_container = tk.Frame(preview_frame, bg="#ffffff", bd=2, relief=tk.SUNKEN, padx=5, pady=5)
        preview1x_container.pack(fill=tk.BOTH, expand=True, pady=5)
        tk.Label(preview1x_container, text="1x Preview", font=("Inter", 10, "bold"), bg="#ffffff").pack(pady=2)
        self.preview1x_canvas = tk.Canvas(preview1x_container, width=128, height=64, bg="white", bd=1, relief=tk.SOLID)
        self.preview1x_canvas.pack(pady=5)
        self.preview1x_dims_label = tk.Label(preview1x_container, text="", font=("Inter", 8), bg="#ffffff")
        self.preview1x_dims_label.pack(pady=2)

        # 2x Preview
        preview2x_container = tk.Frame(preview_frame, bg="#ffffff", bd=2, relief=tk.SUNKEN, padx=5, pady=5)
        preview2x_container.pack(fill=tk.BOTH, expand=True, pady=5)
        tk.Label(preview2x_container, text="2x Preview", font=("Inter", 10, "bold"), bg="#ffffff").pack(pady=2)
        self.preview2x_canvas = tk.Canvas(preview2x_container, width=256, height=128, bg="white", bd=1, relief=tk.SOLID)
        self.preview2x_canvas.pack(pady=5)
        self.preview2x_dims_label = tk.Label(preview2x_container, text="", font=("Inter", 8), bg="#ffffff")
        self.preview2x_dims_label.pack(pady=2)

        # Bind canvas resize event for initial drawing and window resizing
        self.main_canvas.bind("<Configure>", self.on_canvas_configure)

    def on_canvas_configure(self, event):
        # This is called when the canvas size changes (e.g., window resize)
        self.draw_canvas()

    def load_media(self):
        file_path = filedialog.askopenfilename(filetypes=[
            ("Image files", "*.png;*.jpg;*.jpeg;*.bmp"),
            ("Video files", "*.mp4;*.avi;*.mov;*.mkv"),
            ("GIF files", "*.gif"), # Added GIF
            ("All files", "*.*")
        ])
        if not file_path:
            return

        self.media_file_name = os.path.splitext(os.path.basename(file_path))[0]
        file_extension = os.path.splitext(file_path)[1].lower()

        self.original_image = None
        self.video_frames = []
        self.current_frame_index = -1
        self.is_sequence_loaded = False # Renamed from is_video_loaded
        self.transformed_image = None

        if file_extension in ['.png', '.jpg', '.jpeg', '.bmp']:
            try:
                self.original_image = Image.open(file_path).convert("RGB")
                self.transformed_image = self.original_image.copy()
                self.is_sequence_loaded = False
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {e}")
                return
        elif file_extension in ['.mp4', '.avi', '.mov', '.mkv']:
            try:
                cap = cv2.VideoCapture(file_path)
                if not cap.isOpened():
                    raise IOError("Could not open video file.")

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    # Convert OpenCV BGR image to PIL RGB image
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(frame_rgb)
                    self.video_frames.append(pil_image)
                cap.release()

                if not self.video_frames:
                    messagebox.showerror("Error", "No frames found in video.")
                    return

                self.is_sequence_loaded = True
                self.current_frame_index = 0
                self.transformed_image = self.video_frames[self.current_frame_index]

            except Exception as e:
                messagebox.showerror("Error", f"Failed to load video: {e}\n"
                                               "Please ensure OpenCV is installed and video codecs are available.")
                self.video_frames = []
                self.is_sequence_loaded = False
                self.current_frame_index = -1
                self.transformed_image = None
                return
        elif file_extension == '.gif': # Handle GIF files
            try:
                gif_image = Image.open(file_path)
                if not hasattr(gif_image, 'n_frames'):
                    messagebox.showerror("Error", "Not an animated GIF or corrupted file.")
                    return

                for i in range(gif_image.n_frames):
                    gif_image.seek(i)
                    # Convert to RGB to ensure consistent format
                    self.video_frames.append(gif_image.convert("RGB")) 
                
                if not self.video_frames:
                    messagebox.showerror("Error", "No frames found in GIF.")
                    return

                self.is_sequence_loaded = True
                self.current_frame_index = 0
                self.transformed_image = self.video_frames[self.current_frame_index]

            except Exception as e:
                messagebox.showerror("Error", f"Failed to load GIF: {e}")
                self.video_frames = []
                self.is_sequence_loaded = False
                self.current_frame_index = -1
                self.transformed_image = None
                return
        else:
            messagebox.showwarning("Unsupported File Type", "Please select a supported image (png, jpg, gif, bmp), video (mp4, avi, mov, mkv), or GIF file.")
            return

        self.reset_view_and_selection()
        self.set_transform_buttons_state(True)
        self.set_sequence_nav_buttons_state(self.is_sequence_loaded)

        if self.is_sequence_loaded:
            self.frame_slider.config(to=len(self.video_frames) - 1, state=tk.NORMAL)
            self.frame_slider.set(self.current_frame_index)
            self.update_frame_label()
            self.start_frame_var.set("1")
            self.end_frame_var.set(str(len(self.video_frames)))
        else:
            self.frame_slider.config(to=0, state=tk.DISABLED)
            self.frame_slider.set(0)
            self.frame_label.config(text="Frame: -/-")
            self.start_frame_var.set("1")
            self.end_frame_var.set("0") # Reset for single image


    def draw_canvas(self):
        self.main_canvas.delete("all")
        if not self.transformed_image:
            return

        canvas_width = self.main_canvas.winfo_width()
        canvas_height = self.main_canvas.winfo_height()

        img_width = self.transformed_image.width * self.zoom_scale
        img_height = self.transformed_image.height * self.zoom_scale

        # Adjust offset to keep image within bounds or centered
        if img_width > canvas_width:
            self.offset_x = max(min(self.offset_x, 0), canvas_width - img_width)
        else:
            self.offset_x = (canvas_width - img_width) / 2

        if img_height > canvas_height:
            self.offset_y = max(min(self.offset_y, 0), canvas_height - img_height)
        else:
            self.offset_y = (canvas_height - img_height) / 2

        # Create a scaled version of the transformed image for display
        display_img_pil = self.transformed_image.resize((int(img_width), int(img_height)), Image.LANCZOS)
        self.display_image_tk = ImageTk.PhotoImage(display_img_pil)
        self.main_canvas.create_image(self.offset_x, self.offset_y, anchor=tk.NW, image=self.display_image_tk)

        # Draw selection rectangle and handles
        if self.selection_rect['width'] > 0 and self.selection_rect['height'] > 0:
            canvas_x1 = self.selection_rect['x'] * self.zoom_scale + self.offset_x
            canvas_y1 = self.selection_rect['y'] * self.zoom_scale + self.offset_y
            canvas_x2 = canvas_x1 + self.selection_rect['width'] * self.zoom_scale
            canvas_y2 = canvas_y1 + self.selection_rect['height'] * self.zoom_scale

            self.selection_id = self.main_canvas.create_rectangle(
                canvas_x1, canvas_y1, canvas_x2, canvas_y2,
                outline="#3b82f6", dash=(4, 2), width=2, tags="selection"
            )

            handle_size = 12
            handle_offset = handle_size / 2

            # Clear previous handles
            for tag in self.handle_ids.values():
                self.main_canvas.delete(tag)
            self.handle_ids = {}

            # Draw handles
            self.handle_ids['tl'] = self.main_canvas.create_oval(
                canvas_x1 - handle_offset, canvas_y1 - handle_offset,
                canvas_x1 + handle_offset, canvas_y1 + handle_offset,
                fill="#3b82f6", outline="white", width=1, tags="handle_tl"
            )
            self.handle_ids['tr'] = self.main_canvas.create_oval(
                canvas_x2 - handle_offset, canvas_y1 - handle_offset,
                canvas_x2 + handle_offset, canvas_y1 + handle_offset,
                fill="#3b82f6", outline="white", width=1, tags="handle_tr"
            )
            self.handle_ids['bl'] = self.main_canvas.create_oval(
                canvas_x1 - handle_offset, canvas_y2 - handle_offset,
                canvas_x1 + handle_offset, canvas_y2 + handle_offset,
                fill="#3b82f6", outline="white", width=1, tags="handle_bl"
            )
            self.handle_ids['br'] = self.main_canvas.create_oval(
                canvas_x2 - handle_offset, canvas_y2 - handle_offset,
                canvas_x2 + handle_offset, canvas_y2 + handle_offset,
                fill="#3b82f6", outline="white", width=1, tags="handle_br"
            )

            # Bring selection and handles to front
            self.main_canvas.tag_raise("selection")
            self.main_canvas.tag_raise("handle_tl")
            self.main_canvas.tag_raise("handle_tr")
            self.main_canvas.tag_raise("handle_bl")
            self.main_canvas.tag_raise("handle_br")

    def draw_previews(self):
        self.preview1x_canvas.delete("all")
        self.preview2x_canvas.delete("all")
        self.preview1x_dims_label.config(text="")
        self.preview2x_dims_label.config(text="")

        if not self.selected_image_data:
            return

        # Get the currently selected output resolution
        res_str = self.output_resolution_var.get()
        
        # Determine preview dimensions based on selected resolution
        if res_str == "Square (256x64)":
            target_width_preview, target_height_preview = 256, 64
        else:
            target_width_preview, target_height_preview = map(int, res_str.split('x'))

        # 1x Preview
        # Use the selected_image_data, which is already at the target resolution
        preview1x_img_tk = ImageTk.PhotoImage(self.selected_image_data)
        self.preview1x_canvas.config(width=target_width_preview, height=target_height_preview)
        self.preview1x_canvas.create_image(0, 0, anchor=tk.NW, image=preview1x_img_tk)
        self.preview1x_canvas.image = preview1x_img_tk # Keep reference
        self.preview1x_dims_label.config(text=f"{target_width_preview}x{target_height_preview}")

        # 2x Preview
        scaled_2x_img = self.selected_image_data.resize((target_width_preview * 2, target_height_preview * 2), Image.NEAREST)
        preview2x_img_tk = ImageTk.PhotoImage(scaled_2x_img)
        self.preview2x_canvas.config(width=target_width_preview * 2, height=target_height_preview * 2)
        self.preview2x_canvas.create_image(0, 0, anchor=tk.NW, image=preview2x_img_tk)
        self.preview2x_canvas.image = preview2x_img_tk # Keep reference
        self.preview2x_dims_label.config(text=f"{target_width_preview * 2}x{target_height_preview * 2}")


    def reset_view_and_selection(self):
        if not self.transformed_image:
            self.zoom_scale = 1.0
            self.offset_x = 0
            self.offset_y = 0
        else:
            canvas_width = self.main_canvas.winfo_width()
            canvas_height = self.main_canvas.winfo_height()
            if canvas_width == 0 or canvas_height == 0: # Canvas not yet configured
                self.root.after(100, self.reset_view_and_selection) # Retry after a short delay
                return

            self.zoom_scale = min(canvas_width / self.transformed_image.width,
                                  canvas_height / self.transformed_image.height)
            self.offset_x = (canvas_width - self.transformed_image.width * self.zoom_scale) / 2
            self.offset_y = (canvas_height - self.transformed_image.height * self.zoom_scale) / 2

        self.selection_rect = {'x': 0, 'y': 0, 'width': 0, 'height': 0, 'aspectRatio': 'none'}
        self.selected_image_data = None
        self.draw_canvas()
        self.draw_previews()
        self.export_button.config(state=tk.DISABLED)

    def set_transform_buttons_state(self, enabled):
        state = tk.NORMAL if enabled else tk.DISABLED
        self.flip_h_button.config(state=state)
        self.flip_v_button.config(state=state)
        self.rotate_button.config(state=state)

    def set_sequence_nav_buttons_state(self, enabled): # Renamed from set_video_nav_buttons_state
        state = tk.NORMAL if enabled else tk.DISABLED
        self.prev_frame_button.config(state=state)
        self.next_frame_button.config(state=state)
        # Slider state is handled separately in load_media

    def update_frame_label(self):
        if self.is_sequence_loaded and self.video_frames:
            self.frame_label.config(text=f"Frame: {self.current_frame_index + 1}/{len(self.video_frames)}")
        else:
            self.frame_label.config(text="Frame: -/-")

    # --- Sequence Navigation Methods (Video/GIF) ---
    def show_frame(self, index):
        if not self.is_sequence_loaded or not self.video_frames:
            return
        
        index = int(index) # Tkinter scale passes float
        if 0 <= index < len(self.video_frames):
            self.current_frame_index = index
            self.transformed_image = self.video_frames[self.current_frame_index]
            self.draw_canvas()
            self.update_frame_label()
            self.process_selection() # Re-process selection for the new frame
        
        # Removed: self.frame_slider.set(self.current_frame_index) to prevent recursion
        # The slider's position is already updated by the user's interaction
        # or by the explicit call if show_frame is called from elsewhere (e.g. next/prev buttons)
        # In the latter case, the slider's value will be updated by the next/prev button logic
        # which directly calls show_frame with the new index.
        # If the user drags the slider, the slider's internal state is already correct.


    def next_frame(self):
        if self.is_sequence_loaded and self.current_frame_index < len(self.video_frames) - 1:
            self.show_frame(self.current_frame_index + 1)
            self.frame_slider.set(self.current_frame_index) # Explicitly set slider for button clicks

    def prev_frame(self):
        if self.is_sequence_loaded and self.current_frame_index > 0:
            self.show_frame(self.current_frame_index - 1)
            self.frame_slider.set(self.current_frame_index) # Explicitly set slider for button clicks

    def on_frame_slider_change(self, value):
        self.show_frame(int(float(value)))

    # --- Image Transformation Methods ---
    def apply_transform(self, transform_func):
        if self.transformed_image:
            # If sequence (video/GIF), apply to the current frame only for display, but transformations are not persisted to video_frames list
            # If single image, apply to transformed_image (which is a copy of original_image)
            if self.is_sequence_loaded:
                # For sequence, transformations are temporary for the displayed frame
                # They are not applied to the underlying video_frames list
                # This ensures the original frames are available for export
                temp_img = self.transformed_image.copy()
                self.transformed_image = transform_func(temp_img)
            else:
                # For single image, apply directly to the transformed_image
                self.transformed_image = transform_func(self.transformed_image)
            self.reset_view_and_selection()

    def flip_horizontal(self):
        self.apply_transform(lambda img: img.transpose(Image.FLIP_LEFT_RIGHT))

    def flip_vertical(self):
        self.apply_transform(lambda img: img.transpose(Image.FLIP_TOP_BOTTOM))

    def rotate_clockwise(self):
        self.apply_transform(lambda img: img.transpose(Image.ROTATE_270)) # ROTATE_270 is 90 deg clockwise

    # --- Canvas Interaction ---
    def get_image_coords(self, canvas_x, canvas_y):
        """Converts canvas coordinates to image coordinates."""
        img_x = (canvas_x - self.offset_x) / self.zoom_scale
        img_y = (canvas_y - self.offset_y) / self.zoom_scale
        return img_x, img_y

    def on_mouse_down(self, event):
        if not self.transformed_image:
            return

        self.is_panning = False
        self.is_drawing_new_selection = False
        self.is_dragging_existing_selection = False
        self.is_resizing = False
        self.active_handle = None

        mouse_x, mouse_y = event.x, event.y

        # Check if clicking on a handle
        handle_size = 12
        for handle_tag in ["handle_tl", "handle_tr", "handle_bl", "handle_br"]:
            item_ids = self.main_canvas.find_withtag(handle_tag)
            if item_ids:
                x1, y1, x2, y2 = self.main_canvas.coords(item_ids[0])
                if x1 <= mouse_x <= x2 and y1 <= mouse_y <= y2:
                    self.is_resizing = True
                    self.active_handle = handle_tag.replace("handle_", "")
                    
                    # Determine fixed point (opposite corner) in image coordinates
                    if self.active_handle == 'tl':
                        self.fixed_point_x = self.selection_rect['x'] + self.selection_rect['width']
                        self.fixed_point_y = self.selection_rect['y'] + self.selection_rect['height']
                    elif self.active_handle == 'tr':
                        self.fixed_point_x = self.selection_rect['x']
                        self.fixed_point_y = self.selection_rect['y'] + self.selection_rect['height']
                    elif self.active_handle == 'bl':
                        self.fixed_point_x = self.selection_rect['x'] + self.selection_rect['width']
                        self.fixed_point_y = self.selection_rect['y']
                    elif self.active_handle == 'br':
                        self.fixed_point_x = self.selection_rect['x']
                        self.fixed_point_y = self.selection_rect['y']
                    
                    self.main_canvas.config(cursor=self.get_handle_cursor(self.active_handle))
                    return

        # Check if clicking inside existing selection (for dragging)
        if self.selection_id:
            x1, y1, x2, y2 = self.main_canvas.coords(self.selection_id)
            if x1 <= mouse_x <= x2 and y1 <= mouse_y <= y2:
                self.is_dragging_existing_selection = True
                self.initial_selection_mouse_offset_x = mouse_x - x1
                self.initial_selection_mouse_offset_y = mouse_y - y1
                self.main_canvas.config(cursor="fleur") # Move cursor
                return

        # If not resizing or dragging, then it's either a new selection or panning
        if event.num == 1: # Left mouse button
            self.is_drawing_new_selection = True
            self.new_selection_start_x, self.new_selection_start_y = mouse_x, mouse_y
            self.selection_rect = {'x': 0, 'y': 0, 'width': 0, 'height': 0, 'aspectRatio': 'none'}
            self.selected_image_data = None
            self.export_button.config(state=tk.DISABLED)
            self.draw_previews() # Clear previews
            self.main_canvas.config(cursor="crosshair")
        elif event.num == 3: # Right mouse button
            self.is_panning = True
            self.last_mouse_x, self.last_mouse_y = mouse_x, mouse_y
            self.main_canvas.config(cursor="hand2") # Grabbing cursor

    def on_mouse_move(self, event):
        if not self.transformed_image:
            return

        mouse_x, mouse_y = event.x, event.y

        if self.is_panning:
            dx = mouse_x - self.last_mouse_x
            dy = mouse_y - self.last_mouse_y
            self.offset_x += dx
            self.offset_y += dy
            self.last_mouse_x, self.last_mouse_y = mouse_x, mouse_y
            self.draw_canvas()
        elif self.is_dragging_existing_selection:
            # Calculate new top-left corner of selection in canvas coordinates
            new_canvas_x = mouse_x - self.initial_selection_mouse_offset_x
            new_canvas_y = mouse_y - self.initial_selection_mouse_offset_y

            # Convert back to transformed image coordinates
            new_selection_img_x, new_selection_img_y = self.get_image_coords(new_canvas_x, new_canvas_y)

            # Clamp to transformed image boundaries
            new_selection_img_x = max(0, min(new_selection_img_x, self.transformed_image.width - self.selection_rect['width']))
            new_selection_img_y = max(0, min(new_selection_img_y, self.transformed_image.height - self.selection_rect['height']))

            self.selection_rect['x'] = new_selection_img_x
            self.selection_rect['y'] = new_selection_img_y
            self.draw_canvas()
        elif self.is_resizing:
            current_img_x, current_img_y = self.get_image_coords(mouse_x, mouse_y)

            new_x = self.selection_rect['x']
            new_y = self.selection_rect['y']
            new_width = self.selection_rect['width']
            new_height = self.selection_rect['height']

            # Get target aspect ratio from selected output resolution
            res_str = self.output_resolution_var.get()
            if res_str == "Square (256x64)":
                target_aspect_ratio = 1.0 # Selection is square
            else:
                target_width_res, target_height_res = map(int, res_str.split('x'))
                target_aspect_ratio = target_width_res / target_height_res

            if self.active_handle == 'tl':
                new_x = current_img_x
                new_y = current_img_y
                new_width = self.fixed_point_x - new_x
                new_height = self.fixed_point_y - new_y
            elif self.active_handle == 'tr':
                new_x = self.fixed_point_x
                new_y = current_img_y
                new_width = current_img_x - new_x
                new_height = self.fixed_point_y - new_y
            elif self.active_handle == 'bl':
                new_x = current_img_x
                new_y = self.fixed_point_y
                new_width = self.fixed_point_x - new_x
                new_height = current_img_y - new_y
            elif self.active_handle == 'br':
                new_x = self.fixed_point_x
                new_y = self.fixed_point_y
                new_width = current_img_x - new_x
                new_height = current_img_y - new_y

            # Ensure positive width/height, adjust origin if necessary
            if new_width < 0:
                new_x += new_width
                new_width = abs(new_width)
            if new_height < 0:
                new_y += new_height
                new_height = abs(new_height)

            # Enforce selected output resolution aspect ratio
            if new_width > 0 and new_height > 0:
                current_aspect = new_width / new_height
                if abs(current_aspect - target_aspect_ratio) > 0.01: # Check if significantly different
                    # Adjust based on which dimension changed more
                    if abs(current_img_x - self.fixed_point_x) > abs(current_img_y - self.fixed_point_y):
                        new_height = new_width / target_aspect_ratio
                    else:
                        new_width = new_height * target_aspect_ratio

            # Clamp to transformed image boundaries
            new_x = max(0, min(new_x, self.transformed_image.width))
            new_y = max(0, min(new_y, self.transformed_image.height))
            new_width = min(new_width, self.transformed_image.width - new_x)
            new_height = min(new_height, self.transformed_image.height - new_y)

            self.selection_rect['x'] = new_x
            self.selection_rect['y'] = new_y
            self.selection_rect['width'] = new_width
            self.selection_rect['height'] = new_height
            self.draw_canvas()
        elif self.is_drawing_new_selection:
            current_selection_width = mouse_x - self.new_selection_start_x
            current_selection_height = mouse_y - self.new_selection_start_y

            # Get target aspect ratio from selected output resolution
            res_str = self.output_resolution_var.get()
            if res_str == "Square (256x64)":
                target_aspect_ratio = 1.0 # Selection is square
            else:
                target_width_res, target_height_res = map(int, res_str.split('x'))
                target_aspect_ratio = target_width_res / target_height_res

            effective_width = current_selection_width
            effective_height = current_selection_height

            # Adjust based on the target aspect ratio
            if abs(current_selection_width) > abs(current_selection_height * target_aspect_ratio):
                effective_height = current_selection_width / target_aspect_ratio
            else:
                effective_width = current_selection_height * target_aspect_ratio

            final_width = abs(effective_width)
            final_height = abs(effective_height)
            final_x_canvas = min(self.new_selection_start_x, self.new_selection_start_x + effective_width)
            final_y_canvas = min(self.new_selection_start_y, self.new_selection_start_y + effective_height)

            # Convert canvas coordinates to image coordinates
            temp_selection_img_x, temp_selection_img_y = self.get_image_coords(final_x_canvas, final_y_canvas)
            temp_selection_img_width = final_width / self.zoom_scale
            temp_selection_img_height = final_height / self.zoom_scale

            # Clamp to transformed image boundaries
            temp_selection_img_x = max(0, temp_selection_img_x)
            temp_selection_img_y = max(0, temp_selection_img_y)
            temp_selection_img_width = min(temp_selection_img_width, self.transformed_image.width - temp_selection_img_x)
            temp_selection_img_height = min(temp_selection_img_height, self.transformed_image.height - temp_selection_img_y)

            self.selection_rect['x'] = temp_selection_img_x
            self.selection_rect['y'] = temp_selection_img_y
            self.selection_rect['width'] = temp_selection_img_width
            self.selection_rect['height'] = temp_selection_img_height
            self.draw_canvas()

    def on_mouse_up(self, event):
        self.is_panning = False
        self.is_drawing_new_selection = False
        self.is_dragging_existing_selection = False
        self.is_resizing = False
        self.active_handle = None
        self.main_canvas.config(cursor="arrow") # Default cursor

        if self.selection_rect['width'] > 0 and self.selection_rect['height'] > 0:
            self.process_selection()
        else:
            self.draw_previews()
            self.export_button.config(state=tk.DISABLED)

    def on_mouse_wheel(self, event):
        if not self.transformed_image:
            return

        zoom_factor = 1.1
        mouse_x, mouse_y = event.x, event.y

        old_zoom_scale = self.zoom_scale
        if event.delta > 0 or event.num == 4: # Zoom in (Windows/macOS delta > 0, Linux num == 4)
            self.zoom_scale *= zoom_factor
        else: # Zoom out (Windows/macOS delta < 0, Linux num == 5)
            self.zoom_scale /= zoom_factor

        self.zoom_scale = max(0.1, min(self.zoom_scale, 10.0)) # Clamp zoom

        # Adjust offset to zoom towards mouse pointer
        self.offset_x = mouse_x - ((mouse_x - self.offset_x) / old_zoom_scale) * self.zoom_scale
        self.offset_y = mouse_y - ((mouse_y - self.offset_y) / old_zoom_scale) * self.zoom_scale
        
        self.draw_canvas()

    def get_handle_cursor(self, handle_id):
        """Returns the appropriate cursor for a given handle."""
        if handle_id == 'tl' or handle_id == 'br':
            return "sizing nwse"
        elif handle_id == 'tr' or handle_id == 'bl':
            return "sizing nesw"
        return "arrow"

    def on_resolution_change(self, event=None):
        """Called when a new resolution is selected from the combobox."""
        res_str = self.output_resolution_var.get()
        
        # Set the aspect ratio for selection based on the chosen output resolution
        if res_str == "128x64" or res_str == "256x64":
            self.selection_rect['aspectRatio'] = '2:1'
        elif res_str == "64x128":
            self.selection_rect['aspectRatio'] = '1:2'
        elif res_str == "128x128" or res_str == "Square (256x64)": # Square selection for 128x128 and Square (256x64)
            self.selection_rect['aspectRatio'] = '1:1'
        else:
            self.selection_rect['aspectRatio'] = 'none' # Fallback, though current options cover all cases

        # Re-process the current selection to update previews with new resolution
        self.process_selection()
        self.draw_canvas() # Redraw canvas to potentially update selection rectangle aspect ratio visually

    def process_selection(self, image_to_process=None):
        """
        Processes the selected rectangular area.
        If image_to_process is provided, it uses that image instead of self.transformed_image.
        This is useful for processing all video/GIF frames without changing the displayed frame.
        """
        source_image = image_to_process if image_to_process is not None else self.transformed_image

        if not source_image or self.selection_rect['width'] <= 0 or self.selection_rect['height'] <= 0:
            self.selected_image_data = None
            if image_to_process is None: # Only update previews if processing the displayed image
                self.draw_previews()
                self.export_button.config(state=tk.DISABLED)
            return None # Return None if no valid data

        # Ensure selection coordinates are integers for Pillow's crop
        x = int(self.selection_rect['x'])
        y = int(self.selection_rect['y'])
        width = int(self.selection_rect['width'])
        height = int(self.selection_rect['height'])

        # Clamp selection to image bounds before cropping
        x = max(0, x)
        y = max(0, y)
        width = min(width, source_image.width - x)
        height = min(height, source_image.height - y)

        if width <= 0 or height <= 0:
            self.selected_image_data = None
            if image_to_process is None:
                self.draw_previews()
                self.export_button.config(state=tk.DISABLED)
            return None

        cropped_img = source_image.crop((x, y, x + width, y + height))

        res_str = self.output_resolution_var.get()
        
        if res_str == "Square (256x64)":
            # Ensure the cropped image is square, then resize it to 128x128 for consistent splitting
            min_dim = min(cropped_img.width, cropped_img.height)
            # Crop to a perfect square from the top-left of the current cropped_img
            square_cropped_img = cropped_img.crop((0, 0, min_dim, min_dim))
            
            # Now, resize this square image to 128x128 as an intermediate step
            scaled_square_img = square_cropped_img.resize((128, 128), Image.LANCZOS)

            # Split the 128x128 square image into top (128x64) and bottom (128x64) halves
            top_half_img = scaled_square_img.crop((0, 0, 128, 64))
            bottom_half_img = scaled_square_img.crop((0, 64, 128, 128))

            # Create a new 256x64 image
            final_img = Image.new('RGB', (256, 64))
            
            # Paste the top half to the left (0,0) and the bottom half to the right (128,0)
            final_img.paste(top_half_img, (0, 0))
            final_img.paste(bottom_half_img, (128, 0))
            
            scaled_img = final_img
        else:
            # For other resolutions, directly resize
            target_width, target_height = map(int, res_str.split('x'))
            scaled_img = cropped_img.resize((target_width, target_height), Image.LANCZOS)
        
        if image_to_process is None: # Only update previews if processing the displayed image
            self.selected_image_data = scaled_img
            self.draw_previews()
            self.export_button.config(state=tk.NORMAL)
        
        return scaled_img # Return the processed PIL Image for export

    def convert_image_to_rgb565_bytes(self, pil_image):
        """Converts a PIL Image to a list of RGB565 bytes (Little Endian)."""
        pixel_data = pil_image.getdata() # Get pixel data as list of (R, G, B) tuples
        rgb565_bytes = []
        for r, g, b in pixel_data:
            # Convert RGB888 to RGB565
            r5 = r >> 3
            g6 = g >> 2
            b5 = b >> 3
            rgb565 = (r5 << 11) | (g6 << 5) | b5

            # Store as Little Endian (LSB first, then MSB)
            rgb565_bytes.append(rgb565 & 0xFF)         # LSB
            rgb565_bytes.append((rgb565 >> 8) & 0xFF)  # MSB
        return rgb565_bytes

    def _update_progress_ui(self, current_frame, total_frames):
        """Updates the progress bar and label on the main thread."""
        self.progress_label.config(text=f"Processing: {current_frame}/{total_frames} frames")
        self.progress_bar["value"] = current_frame
        self.root.update_idletasks()

    def _hide_progress_ui(self):
        """Hides the progress bar and resets label on the main thread."""
        self.progress_frame.pack_forget()
        self.progress_bar["value"] = 0
        self.progress_label.config(text="")
        self.root.update_idletasks()

    def _perform_export(self, file_path):
        """
        The actual export logic, run in a separate thread to keep the GUI responsive.
        Writes frames incrementally to the file.
        """
        res_str = self.output_resolution_var.get()
        if res_str == "Square (256x64)":
            target_width, target_height = 256, 64
        else:
            target_width, target_height = map(int, res_str.split('x'))

        total_frames_to_export = 0
        start_idx = 0
        end_idx = 0

        try:
            if self.is_sequence_loaded and self.video_frames:
                total_available_frames = len(self.video_frames)
                
                # Get and validate start/end frames from UI
                try:
                    start_frame = int(self.start_frame_var.get())
                    end_frame = int(self.end_frame_var.get())
                except ValueError:
                    self.root.after(0, lambda: messagebox.showerror("Export Error", "Start and End Frame inputs must be valid integers."))
                    return

                if not (1 <= start_frame <= total_available_frames and 1 <= end_frame <= total_available_frames):
                    self.root.after(0, lambda: messagebox.showerror("Export Error", f"Start/End Frame must be between 1 and {total_available_frames}."))
                    return
                
                if start_frame > end_frame:
                    self.root.after(0, lambda: messagebox.showerror("Export Error", "Start Frame cannot be greater than End Frame."))
                    return
                
                start_idx = start_frame - 1 # Convert to 0-based index
                end_idx = end_frame # end_idx is exclusive in range()
                total_frames_to_export = end_idx - start_idx

                self.root.after(0, lambda: self.progress_bar.config(maximum=total_frames_to_export))
                
                num_elements_per_frame = target_width * target_height * 2 # 2 bytes per pixel for RGB565

                array_name = f"{self.media_file_name}_frames_rgb565"
                base_name = os.path.splitext(os.path.basename(file_path))[0].upper().replace('.', '_').replace('-', '_')

                with open(file_path, 'w') as f:
                    # Write header
                    f.write(f"#ifndef {base_name}_H\n")
                    f.write(f"#define {base_name}_H\n\n")
                    f.write("#include <stdint.h>\n\n")
                    f.write(f"// Media: {self.media_file_name} (Video/GIF)\n")
                    f.write(f"// Number of frames: {total_frames_to_export}\n")
                    f.write(f"// Resolution per frame: {target_width}x{target_height}\n") # Use selected resolution
                    f.write("// Format: RGB565 (Little Endian)\n")
                    f.write("// Generated by Image/Video/GIF Cropper and RGB565 Exporter Tool\n\n")
                    f.write(f"static const uint8_t __attribute__((aligned(4))) {array_name}[{total_frames_to_export}][{num_elements_per_frame}] = {{\n")

                    # Write frames incrementally
                    for i in range(start_idx, end_idx):
                        current_export_frame_num = i - start_idx + 1
                        self.root.after(0, lambda idx=current_export_frame_num: self._update_progress_ui(idx, total_frames_to_export))

                        # Pass target_width and target_height to process_selection explicitly for consistency
                        processed_frame = self.process_selection(image_to_process=self.video_frames[i])
                        if processed_frame:
                            frame_bytes = self.convert_image_to_rgb565_bytes(processed_frame)
                            f.write("    {\n")
                            for j in range(len(frame_bytes)):
                                if j % 16 == 0:
                                    f.write('        ')
                                f.write(f"0x{frame_bytes[j]:02x}")
                                if j < len(frame_bytes) - 1:
                                    f.write(', ')
                                if (j + 1) % 16 == 0 and j < len(frame_bytes) - 1:
                                    f.write('\n')
                            f.write("\n    }")
                            if i < end_idx - 1: # Check against end of selected range
                                f.write(",\n")
                            else:
                                f.write("\n")
                        else:
                            self.root.after(0, lambda f_idx=i+1: messagebox.showwarning("Warning", f"Skipping frame {f_idx} due to invalid selection or processing error."))
                    
                    f.write("};\n\n")
                    f.write(f"#endif // {base_name}_H\n")

            else: # Single image export
                if not self.selected_image_data:
                    self.root.after(0, lambda: messagebox.showinfo("Info", "No image data to export. Please load an image and make a selection."))
                    return

                rgb565_bytes = self.convert_image_to_rgb565_bytes(self.selected_image_data)
                # Use the selected output resolution for the header
                width = target_width
                height = target_height

                base_name = os.path.splitext(os.path.basename(file_path))[0].upper().replace('.', '_').replace('-', '_')
                
                with open(file_path, 'w') as f:
                    f.write(f"#ifndef {base_name}_H\n")
                    f.write(f"#define {base_name}_H\n\n")
                    f.write("#include <stdint.h>\n\n")
                    f.write(f"// Media: {self.media_file_name} (Image)\n")
                    f.write(f"// Resolution: {width}x{height}\n") # Use selected resolution
                    f.write("// Format: RGB565 (Little Endian)\n")
                    f.write("// Generated by Image/Video/GIF Cropper and RGB565 Exporter Tool\n\n")
                    f.write(f"static const uint8_t __attribute__((aligned(4))) {base_name.lower()}_data[] = {{\n")

                    for i in range(len(rgb565_bytes)):
                        if i % 16 == 0:
                            f.write('    ') # Indent
                        f.write(f"0x{rgb565_bytes[i]:02x}")
                        if i < len(rgb565_bytes) - 1:
                            f.write(', ')
                        if (i + 1) % 16 == 0 and i < len(rgb565_bytes) - 1:
                            f.write('\n')
                    f.write("\n};\n\n")
                    f.write(f"#endif // {base_name}_H\n")
            
            self.root.after(0, lambda: messagebox.showinfo("Success", f"Data exported to {os.path.basename(file_path)}"))

        except Exception as e:
            print(f"An error occurred during export processing: {e}")
            self.root.after(0, lambda: messagebox.showerror("Export Error", f"An error occurred during export: {e}\n\nThis might be due to insufficient memory for large files or other processing issues. Please check the console for more details."))
        finally:
            self.root.after(0, self._hide_progress_ui)

    def export_rgb565(self):
        if self.selection_rect['width'] <= 0 or self.selection_rect['height'] <= 0:
            messagebox.showinfo("Info", "Please select an area first.")
            return

        # Determine file name suggestion based on media type and selected output resolution
        res_str = self.output_resolution_var.get()
        if res_str == "Square (256x64)":
            target_width, target_height = 256, 64
        else:
            target_width, target_height = map(int, res_str.split('x'))

        if self.is_sequence_loaded and self.video_frames:
            file_name_suggestion = f"{self.media_file_name}_frames_{target_width}x{target_height}_rgb565.h"
        else:
            file_name_suggestion = f"{self.media_file_name}_{target_width}x{target_height}_rgb565.h"

        # Prompt for file path on the main thread BEFORE starting heavy processing
        file_path = filedialog.asksaveasfilename(
            defaultextension=".h",
            filetypes=[("Header files", "*.h")],
            initialfile=file_name_suggestion
        )

        if not file_path:
            messagebox.showinfo("Export Cancelled", "File export was cancelled by the user.")
            return

        # Show progress bar and label
        self.progress_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        self.progress_bar["value"] = 0
        self.progress_label.config(text="Starting export...")
        self.root.update_idletasks() # Force UI update

        # Start the export process in a new thread, passing the selected file_path
        export_thread = threading.Thread(target=self._perform_export, args=(file_path,))
        export_thread.daemon = True # Allow the thread to exit with the main application
        export_thread.start()
        messagebox.showinfo("Export Started", "Exporting frames in the background. You will be notified when it's complete.")


# Main application entry point
if __name__ == "__main__":
    root = tk.Tk()
    app = ImageCropperApp(root)
    root.mainloop()
