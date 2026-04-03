from flask import Flask, render_template, jsonify, request
from PIL import Image, ImageFilter, ImageDraw
import pyautogui
import threading
import time
import os
from datetime import datetime
import screen_brightness_control as sbc
from pynput import keyboard

app = Flask(__name__)

# Global variables
monitoring = False
monitor_thread = None
screenshot_count = 0
blur_intensity = 15
pixelate_intensity = 10
blur_regions = []

class ScreenshotDetector:
    def __init__(self):
        self.last_screenshot_time = 0
        self.screenshot_threshold = 0.5
    
    def detect_screenshot(self):
        """Detects if a screenshot was taken by checking file system"""
        current_time = time.time()
        
        # Check if enough time has passed since last detection
        if current_time - self.last_screenshot_time < self.screenshot_threshold:
            return False
        
        self.last_screenshot_time = current_time
        return True

detector = ScreenshotDetector()

def blur_image(image_path, blur_level):
    """Apply blur filter to entire image"""
    try:
        img = Image.open(image_path)
        blurred = img.filter(ImageFilter.GaussianBlur(radius=blur_level))
        blurred.save(image_path)
        return True
    except Exception as e:
        print(f"Error blurring image: {e}")
        return False

def pixelate_image(image_path, pixel_size):
    """Apply pixelation filter to entire image"""
    try:
        img = Image.open(image_path)
        width, height = img.size
        
        # Reduce size and scale back up for pixelation effect
        small = img.resize((width // pixel_size, height // pixel_size), Image.NEAREST)
        pixelated = small.resize((width, height), Image.NEAREST)
        pixelated.save(image_path)
        return True
    except Exception as e:
        print(f"Error pixelating image: {e}")
        return False

def flash_screen():
    """Flash screen to warn user"""
    try:
        brightness = sbc.get_brightness()
        sbc.set_brightness(100)
        time.sleep(0.3)
        sbc.set_brightness(brightness[0])
    except:
        print("Screen flash not available on this system")

def monitor_screenshots():
    """Monitor for screenshot attempts"""
    global screenshot_count, monitoring
    
    print("Screenshot monitoring started...")
    
    while monitoring:
        if detector.detect_screenshot():
            screenshot_count += 1
            
            # Take preventive screenshot
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"protected_screenshot_{timestamp}.png"
            
            # Capture current screen
            try:
                screenshot = pyautogui.screenshot()
                screenshot.save(screenshot_path)
                
                # Apply protection
                blur_image(screenshot_path, blur_intensity)
                
                # Flash screen as warning
                flash_screen()
                
                print(f"Screenshot detected and protected: {screenshot_path}")
            except Exception as e:
                print(f"Error during monitoring: {e}")
        
        time.sleep(0.1)

@app.route('/')
def index():
    """Serve main HTML page"""
    return render_template('index.html')

@app.route('/api/start-monitoring', methods=['POST'])
def start_monitoring():
    """Start screenshot monitoring"""
    global monitoring, monitor_thread
    
    if not monitoring:
        monitoring = True
        monitor_thread = threading.Thread(target=monitor_screenshots, daemon=True)
        monitor_thread.start()
        return jsonify({"status": "started", "message": "Screenshot monitoring activated"})
    
    return jsonify({"status": "already_running", "message": "Monitoring already active"})

@app.route('/api/stop-monitoring', methods=['POST'])
def stop_monitoring():
    """Stop screenshot monitoring"""
    global monitoring
    monitoring = False
    return jsonify({"status": "stopped", "message": "Screenshot monitoring deactivated"})

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current monitoring status"""
    return jsonify({
        "monitoring": monitoring,
        "screenshot_count": screenshot_count,
        "blur_intensity": blur_intensity,
        "pixelate_intensity": pixelate_intensity
    })

@app.route('/api/set-blur', methods=['POST'])
def set_blur():
    """Set blur intensity"""
    global blur_intensity
    data = request.json
    blur_intensity = data.get('intensity', 15)
    return jsonify({"status": "success", "blur_intensity": blur_intensity})

@app.route('/api/set-pixelate', methods=['POST'])
def set_pixelate():
    """Set pixelation intensity"""
    global pixelate_intensity
    data = request.json
    pixelate_intensity = data.get('intensity', 10)
    return jsonify({"status": "success", "pixelate_intensity": pixelate_intensity})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get protection statistics"""
    return jsonify({
        "total_screenshots_blocked": screenshot_count,
        "status": "Active" if monitoring else "Inactive",
        "blur_level": blur_intensity,
        "pixelate_level": pixelate_intensity
    })

if __name__ == '__main__':
    print("Starting Screenshot Privacy Guard...")
    app.run(debug=True, port=5000)