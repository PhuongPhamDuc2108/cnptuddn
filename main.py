import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import cv2
from PIL import Image, ImageTk
import os
import json
from deepface import DeepFace
import bcrypt # Thư viện để mã hóa mật khẩu

# --- CẤU HÌNH GIAO DIỆN ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# --- CÁC BIẾN TOÀN CỤC VÀ HÀM HỖ TRỢ ---
DB_IMG_PATH = "database"
DB_JSON_PATH = "user_data.json"
os.makedirs(DB_IMG_PATH, exist_ok=True)

class FaceRecognitionApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Phần mềm công ty - Đăng nhập")
        self.geometry("900x700")

        # Biến cho camera
        self.cap = None
        self.is_camera_on = False
        self.current_frame = None

        # Tải database người dùng
        self.user_database = self.load_user_database()

        # Tạo container chính
        container = ctk.CTkFrame(self)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (LoginPage, RegisterPage, MainPage):
            page_name = F.__name__
            frame = F(parent=container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginPage")

    def show_frame(self, page_name):
        '''Hiển thị một frame dựa trên tên'''
        frame = self.frames[page_name]
        frame.tkraise()

    def load_user_database(self):
        if os.path.exists(DB_JSON_PATH):
            with open(DB_JSON_PATH, 'r') as f:
                return json.load(f)
        return {}

    def save_user_database(self):
        with open(DB_JSON_PATH, 'w') as f:
            json.dump(self.user_database, f, indent=4)

    def start_camera(self, camera_label):
        if not self.is_camera_on:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                messagebox.showerror("Lỗi Camera", "Không thể mở camera.")
                return
            self.is_camera_on = True
            self.update_camera_feed(camera_label)

    def stop_camera(self, camera_label):
        if self.is_camera_on and self.cap:
            self.is_camera_on = False
            self.cap.release()
            # Xóa ảnh cuối cùng khỏi label
            camera_label.configure(image=None)
            camera_label.image = None

    def update_camera_feed(self, camera_label):
        if self.is_camera_on:
            ret, frame = self.cap.read()
            if ret:
                self.current_frame = frame  # Lưu frame hiện tại
                frame_rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(480, 360))
                camera_label.configure(image=ctk_img)
                camera_label.image = ctk_img
                self.after(10, lambda: self.update_camera_feed(camera_label))


class LoginPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        main_label = ctk.CTkLabel(self, text="ĐĂNG NHẬP", font=ctk.CTkFont(size=24, weight="bold"))
        main_label.pack(pady=20)

        self.username_entry = ctk.CTkEntry(self, placeholder_text="Tên đăng nhập", width=250)
        self.username_entry.pack(pady=12, padx=10)

        self.password_entry = ctk.CTkEntry(self, placeholder_text="Mật khẩu", show="*", width=250)
        self.password_entry.pack(pady=12, padx=10)

        login_button = ctk.CTkButton(self, text="Đăng nhập bằng mật khẩu", command=self.login_with_password)
        login_button.pack(pady=12, padx=10)

        ctk.CTkLabel(self, text="--- HOẶC ---").pack(pady=5)

        self.face_login_button = ctk.CTkButton(self, text="Đăng nhập bằng khuôn mặt", command=self.start_face_login_process)
        self.face_login_button.pack(pady=12, padx=10)

        self.camera_label = ctk.CTkLabel(self, text="")
        self.camera_label.pack(pady=10)
        self.status_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=14))
        self.status_label.pack(pady=10)

        switch_to_register_button = ctk.CTkButton(self, text="Chưa có tài khoản? Đăng ký",
                                                 command=lambda: controller.show_frame("RegisterPage"),
                                                 fg_color="transparent", border_width=1)
        switch_to_register_button.pack(pady=20)

    def login_with_password(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin.")
            return

        user_data = self.controller.user_database.get(username)
        if user_data:
            stored_hashed_password = user_data['password'].encode('utf-8')
            if bcrypt.checkpw(password.encode('utf-8'), stored_hashed_password):
                messagebox.showinfo("Thành công", f"Chào mừng {username}!")
                self.controller.frames["MainPage"].set_welcome_message(username)
                self.controller.show_frame("MainPage")
                # Reset
                self.username_entry.delete(0, 'end')
                self.password_entry.delete(0, 'end')
            else:
                messagebox.showerror("Lỗi", "Sai mật khẩu.")
        else:
            messagebox.showerror("Lỗi", "Người dùng không tồn tại.")

    def start_face_login_process(self):
        username = self.username_entry.get()
        if not username:
            messagebox.showerror("Lỗi", "Vui lòng nhập Tên đăng nhập để xác thực khuôn mặt.")
            return
        if username not in self.controller.user_database:
            messagebox.showerror("Lỗi", f"Người dùng '{username}' không tồn tại trong hệ thống.")
            return

        self.status_label.configure(text="Đang mở camera, vui lòng chờ...", text_color="orange")
        self.controller.start_camera(self.camera_label)
        # Đợi 3 giây để camera ổn định rồi mới xác thực
        self.controller.after(3000, self.verify_face)

    def verify_face(self):
        username = self.username_entry.get()
        self.status_label.configure(text=f"Đang nhận diện {username}...", text_color="orange")

        if self.controller.current_frame is None:
            self.status_label.configure(text="Lỗi camera. Không thể chụp ảnh.", text_color="red")
            return

        temp_image_path = "temp_login.jpg"
        cv2.imwrite(temp_image_path, self.controller.current_frame)
        registered_image_path = self.controller.user_database[username]['image_path']

        try:
            result = DeepFace.verify(
                img1_path=temp_image_path,
                img2_path=registered_image_path,
                model_name="VGG-Face", # Các model khác: "Facenet", "ArcFace", "DeepFace"
                enforce_detection=False
            )

            if result["verified"]:
                self.status_label.configure(text=f"Xác thực thành công! Chào mừng {username}!", text_color="green")
                self.controller.stop_camera(self.camera_label)
                os.remove(temp_image_path)
                self.controller.frames["MainPage"].set_welcome_message(username)
                self.controller.show_frame("MainPage")
                # Reset
                self.username_entry.delete(0, 'end')
                self.password_entry.delete(0, 'end')
            else:
                self.status_label.configure(text="Khuôn mặt không khớp. Vui lòng thử lại.", text_color="red")
                self.controller.stop_camera(self.camera_label)
                os.remove(temp_image_path)

        except Exception as e:
            self.status_label.configure(text="Không tìm thấy khuôn mặt trong ảnh.", text_color="red")
            print(f"Lỗi DeepFace: {e}")
            self.controller.stop_camera(self.camera_label)
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)

class RegisterPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        main_label = ctk.CTkLabel(self, text="ĐĂNG KÝ TÀI KHOẢN MỚI", font=ctk.CTkFont(size=24, weight="bold"))
        main_label.pack(pady=20)

        self.username_entry = ctk.CTkEntry(self, placeholder_text="Tên đăng nhập", width=250)
        self.username_entry.pack(pady=12, padx=10)

        self.password_entry = ctk.CTkEntry(self, placeholder_text="Mật khẩu", show="*", width=250)
        self.password_entry.pack(pady=12, padx=10)

        self.camera_button = ctk.CTkButton(self, text="Mở Camera", command=lambda: self.controller.start_camera(self.camera_label))
        self.camera_button.pack(pady=12, padx=10)

        self.camera_label = ctk.CTkLabel(self, text="")
        self.camera_label.pack(pady=10)

        self.capture_button = ctk.CTkButton(self, text="Chụp ảnh & Đăng ký", command=self.register_user)
        self.capture_button.pack(pady=12, padx=10)

        switch_to_login_button = ctk.CTkButton(self, text="Đã có tài khoản? Đăng nhập",
                                              command=lambda: controller.show_frame("LoginPage"),
                                              fg_color="transparent", border_width=1)
        switch_to_login_button.pack(pady=20)

    def register_user(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ Tên đăng nhập và Mật khẩu.")
            return
        if username in self.controller.user_database:
            messagebox.showerror("Lỗi", "Tên đăng nhập đã tồn tại.")
            return
        if not self.controller.is_camera_on or self.controller.current_frame is None:
            messagebox.showerror("Lỗi", "Vui lòng mở camera và đảm bảo có hình ảnh trước khi chụp.")
            return

        # Lưu ảnh
        image_path = os.path.join(DB_IMG_PATH, f"{username}.jpg")
        cv2.imwrite(image_path, self.controller.current_frame)
        self.controller.stop_camera(self.camera_label)

        # Mã hóa mật khẩu
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        # Lưu thông tin người dùng
        self.controller.user_database[username] = {
            "password": hashed_password.decode('utf-8'),
            "image_path": image_path
        }
        self.controller.save_user_database()

        messagebox.showinfo("Thành công", f"Đã đăng ký thành công cho người dùng '{username}'.")
        # Reset
        self.username_entry.delete(0, 'end')
        self.password_entry.delete(0, 'end')
        self.controller.show_frame("LoginPage")


class MainPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.welcome_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=30, weight="bold"))
        self.welcome_label.pack(pady=40, padx=20)

        info_label = ctk.CTkLabel(self, text="Bạn đã đăng nhập thành công vào hệ thống.", font=ctk.CTkFont(size=16))
        info_label.pack(pady=10)

        logout_button = ctk.CTkButton(self, text="Đăng xuất", command=self.logout)
        logout_button.pack(pady=20)

    def set_welcome_message(self, username):
        self.welcome_label.configure(text=f"Chào mừng, {username}!")

    def logout(self):
        # Dọn dẹp frame login trước khi quay lại
        login_frame = self.controller.frames["LoginPage"]
        login_frame.username_entry.delete(0, 'end')
        login_frame.password_entry.delete(0, 'end')
        login_frame.status_label.configure(text="")
        self.controller.show_frame("LoginPage")

if __name__ == "__main__":
    app = FaceRecognitionApp()
    app.mainloop()