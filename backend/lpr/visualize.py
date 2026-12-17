"""
Overlay cars and license plates onto the video using test_interpolated.csv and produce out.mp4

Usage (from backend/):
  python lpr/visualize.py --video sample.mp4 --csv test_interpolated.csv --output out.mp4
"""
import argparse
import ast
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from plate_crops import save_plate_crop
from progress import write_progress


def parse_args():
    parser = argparse.ArgumentParser(description="Render video with car and plate overlays")
    parser.add_argument("--video", type=str, required=True, help="Input video path")
    parser.add_argument("--csv", type=str, default="test_interpolated.csv", help="Interpolated CSV path")
    parser.add_argument("--output", type=str, default="out.mp4", help="Output video path")
    parser.add_argument("--progress-file", type=str, default="", help="Optional JSON file to report progress to")
    return parser.parse_args()


def reencode_for_browser(input_path: str, output_path: str, video_seconds: float = 0,
                         ffmpeg_progress_path: str = "") -> bool:
    """
    Re-encode video to H.264 using ffmpeg for browser compatibility.
    Returns True if successful, False if ffmpeg not available.
    The time limit allows 10 minutes per minute of video (minimum 10 minutes),
    so long videos can finish while a hung ffmpeg is still stopped eventually.
    """
    import os
    # Check if ffmpeg exists
    ffmpeg_cmd = "ffmpeg"
    found_ffmpeg = False
    
    # First try PATH
    try:
        check_result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=5)
        if check_result.returncode == 0:
            found_ffmpeg = True
            print(f"[INFO] Found ffmpeg in PATH")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    # If not in PATH, try common Windows locations
    if not found_ffmpeg and sys.platform == "win32":
        common_paths = [
            r"C:\Users\borik\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe",
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
            os.path.expanduser(r"~\ffmpeg\bin\ffmpeg.exe"),
            os.path.expanduser(r"~\AppData\Local\ffmpeg\bin\ffmpeg.exe"),
            os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe"),
        ]
        # Also check for any ffmpeg in WinGet packages (dynamic version)
        winget_base = os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Packages")
        if os.path.exists(winget_base):
            for item in os.listdir(winget_base):
                if "FFmpeg" in item or "ffmpeg" in item:
                    potential_path = os.path.join(winget_base, item, "ffmpeg-*-full_build", "bin", "ffmpeg.exe")
                    # Try to find actual versioned directory
                    item_path = os.path.join(winget_base, item)
                    if os.path.isdir(item_path):
                        for subdir in os.listdir(item_path):
                            if "ffmpeg" in subdir.lower() and "build" in subdir.lower():
                                bin_path = os.path.join(item_path, subdir, "bin", "ffmpeg.exe")
                                if os.path.exists(bin_path):
                                    common_paths.insert(0, bin_path)  # Add at beginning for priority
        # Also check in PATH directories
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)
        for path_dir in path_dirs:
            if path_dir.strip():
                common_paths.append(os.path.join(path_dir, "ffmpeg.exe"))
        
        for path in common_paths:
            if path and os.path.exists(path):
                try:
                    check_result = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=5)
                    if check_result.returncode == 0:
                        ffmpeg_cmd = path
                        found_ffmpeg = True
                        print(f"[INFO] Found ffmpeg at: {path}")
                        break
                except:
                    continue
    
    if not found_ffmpeg:
        # Try imageio-ffmpeg as fallback (bundles ffmpeg)
        try:
            import imageio_ffmpeg
            ffmpeg_cmd = imageio_ffmpeg.get_ffmpeg_exe()
            if os.path.exists(ffmpeg_cmd):
                found_ffmpeg = True
                print(f"[INFO] Using imageio-ffmpeg bundled ffmpeg at: {ffmpeg_cmd}")
            else:
                print(f"[WARN] imageio-ffmpeg found but executable missing")
        except ImportError:
            print(f"[ERROR] ffmpeg not found and imageio-ffmpeg not installed.")
            print(f"[ERROR] Installing imageio-ffmpeg... (run: pip install imageio-ffmpeg)")
            return False
        except Exception as e:
            print(f"[WARN] imageio-ffmpeg error: {e}")
    
    if not found_ffmpeg:
        print(f"[ERROR] ffmpeg not found. Please ensure ffmpeg is installed and in your system PATH.")
        print(f"[ERROR] You can download it from: https://ffmpeg.org/download.html")
        print(f"[ERROR] Or install imageio-ffmpeg: pip install imageio-ffmpeg")
        return False
    
    try:
        print(f"[INFO] Starting ffmpeg re-encoding: {input_path} -> {output_path}")
        # Try to re-encode with ffmpeg to H.264
        cmd = [
            ffmpeg_cmd,
            "-i", input_path,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",  # Ensure pixel format is compatible
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",  # Enable streaming
            "-y",  # Overwrite output
        ]
        if ffmpeg_progress_path:
            # ffmpeg appends "frame=N" lines here; the backend turns them into a percentage
            cmd += ["-progress", ffmpeg_progress_path, "-nostats"]
        cmd.append(output_path)
        timeout_s = max(600, int(video_seconds * 10))
        print(f"[INFO] Running: {' '.join(cmd)}")
        print(f"[INFO] Re-encode time limit: {timeout_s / 60:.0f} min (video is {video_seconds / 60:.1f} min)")
        sys.stdout.flush()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        if result.returncode == 0:
            print(f"[INFO] ✓ Successfully re-encoded video to browser-compatible H.264")
            sys.stdout.flush()
            if Path(output_path).exists():
                size = Path(output_path).stat().st_size / (1024 * 1024)
                print(f"[INFO] Output file size: {size:.2f} MB")
                sys.stdout.flush()
            return True
        else:
            print(f"[ERROR] ffmpeg re-encoding failed with code {result.returncode}")
            print(f"[ERROR] STDOUT: {result.stdout[-500:]}")
            print(f"[ERROR] STDERR: {result.stderr[-500:]}")
            return False
    except FileNotFoundError:
        print(f"[ERROR] ffmpeg executable not found at: {ffmpeg_cmd}")
        print(f"[ERROR] Please ensure ffmpeg is installed and accessible.")
        return False
    except subprocess.TimeoutExpired:
        print(f"[ERROR] ffmpeg re-encoding timed out after {timeout_s / 60:.0f} minutes")
        return False
    except Exception as e:
        print(f"[ERROR] ffmpeg re-encoding error: {e}")
        import traceback
        traceback.print_exc()
        return False


def draw_border(img, top_left, bottom_right, color=(0, 255, 0), thickness=10, line_length_x=200, line_length_y=200):
    x1, y1 = top_left
    x2, y2 = bottom_right
    cv2.line(img, (x1, y1), (x1, y1 + line_length_y), color, thickness)
    cv2.line(img, (x1, y1), (x1 + line_length_x, y1), color, thickness)
    cv2.line(img, (x1, y2), (x1, y2 - line_length_y), color, thickness)
    cv2.line(img, (x1, y2), (x1 + line_length_x, y2), color, thickness)
    cv2.line(img, (x2, y1), (x2 - line_length_x, y1), color, thickness)
    cv2.line(img, (x2, y1), (x2, y1 + line_length_y), color, thickness)
    cv2.line(img, (x2, y2), (x2, y2 - line_length_y), color, thickness)
    cv2.line(img, (x2, y2), (x2 - line_length_x, y2), color, thickness)
    return img


def main():
    args = parse_args()
    results = pd.read_csv(args.csv)
    
    # Debug: Check if we have any license plates detected
    plates_detected = results[results['license_number'] != '0']
    print(f"[DEBUG] Total rows: {len(results)}")
    print(f"[DEBUG] Rows with license plates detected: {len(plates_detected)}")
    if len(plates_detected) > 0:
        print(f"[DEBUG] Sample license numbers: {plates_detected['license_number'].head().tolist()}")
    else:
        print(f"[WARN] No license plates detected in CSV! All license_number values are '0'")

    video_path = Path(args.video)
    cap = cv2.VideoCapture(str(video_path))
    # Use H.264 codec for browser compatibility
    fourcc = cv2.VideoWriter_fourcc(*"avc1")  # H.264 codec, widely supported by browsers
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    video_seconds = frame_count / fps if fps and frame_count > 0 else 0
    out = cv2.VideoWriter(args.output, fourcc, fps, (width, height))
    
    if not out.isOpened():
        # Fallback to XVID if avc1 fails
        print("[WARN] avc1 codec not available, trying XVID...")
        fourcc = cv2.VideoWriter_fourcc(*"XVID")
        out = cv2.VideoWriter(args.output, fourcc, fps, (width, height))
        if not out.isOpened():
            raise RuntimeError("Failed to open video writer with any codec")

    license_plate = {}
    for car_id in np.unique(results["car_id"]):
        # Only get rows where license was actually detected (not '0')
        car_data = results[results["car_id"] == car_id]
        detected_plates = car_data[car_data["license_number"] != "0"]
        
        if len(detected_plates) == 0:
            # No plates detected for this car, skip
            license_plate[car_id] = {
                "license_crop": None,
                "license_plate_number": None,
            }
            continue
        
        # Get the plate with highest score
        max_score = np.amax(detected_plates["license_number_score"].astype(float))
        best_plate = detected_plates[detected_plates["license_number_score"].astype(float) == max_score].iloc[0]
        
        license_plate[car_id] = {
            "license_crop": None,
            "license_plate_number": best_plate["license_number"],
        }
        
        # Get the frame where this plate was detected
        frame_num = int(best_plate["frame_nmr"])
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = cap.read()
        
        if not ret:
            print(f"[WARN] Could not read frame {frame_num} for car {car_id}")
            continue

        # Parse bbox
        bbox_str = best_plate["license_plate_bbox"].replace("[ ", "[").replace("   ", " ").replace("  ", " ").replace(" ", ",")
        x1, y1, x2, y2 = ast.literal_eval(bbox_str)

        # Small plate image for the website's plates table
        save_plate_crop(frame, (x1, y1, x2, y2),
                        str(Path(args.output).parent / "plates" / f"car_{int(car_id)}.jpg"))

        # Crop and resize license plate
        license_crop = frame[int(y1) : int(y2), int(x1) : int(x2), :]
        if license_crop.size > 0:
            license_crop = cv2.resize(license_crop, (int((x2 - x1) * 400 / (y2 - y1)), 400))
            license_plate[car_id]["license_crop"] = license_crop
            print(f"[DEBUG] Car {car_id}: Plate '{best_plate['license_number']}' at frame {frame_num}")
        else:
            print(f"[WARN] Empty license crop for car {car_id}")
    
    print(f"[DEBUG] Processed {len([k for k, v in license_plate.items() if v['license_plate_number'] is not None])} cars with detected plates")

    frame_nmr = -1
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    while True:
        ret, frame = cap.read()
        frame_nmr += 1
        if not ret:
            break
        if frame_nmr % 30 == 0:
            write_progress(args.progress_file, "render", (frame_nmr / frame_count) * 100 if frame_count > 0 else 0)
        df_ = results[results["frame_nmr"] == frame_nmr]
        for row_indx in range(len(df_)):
            car_x1, car_y1, car_x2, car_y2 = ast.literal_eval(
                df_.iloc[row_indx]["car_bbox"]
                .replace("[ ", "[")
                .replace("   ", " ")
                .replace("  ", " ")
                .replace(" ", ",")
            )
            draw_border(
                frame,
                (int(car_x1), int(car_y1)),
                (int(car_x2), int(car_y2)),
                (0, 255, 0),
                25,
                line_length_x=200,
                line_length_y=200,
            )

            x1, y1, x2, y2 = ast.literal_eval(
                df_.iloc[row_indx]["license_plate_bbox"]
                .replace("[ ", "[")
                .replace("   ", " ")
                .replace("  ", " ")
                .replace(" ", ",")
            )
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 12)

            car_id = df_.iloc[row_indx]["car_id"]
            plate_info = license_plate.get(car_id, {})
            license_crop = plate_info.get("license_crop")
            plate_number = plate_info.get("license_plate_number")
            
            # Only draw if we have a detected plate
            if license_crop is not None and plate_number is not None and plate_number != "0":
                try:
                    H, W, _ = license_crop.shape
                    
                    # Draw license plate crop above car
                    crop_x_start = int((car_x2 + car_x1 - W) / 2)
                    crop_x_end = int((car_x2 + car_x1 + W) / 2)
                    crop_y_start = int(car_y1) - H - 100
                    crop_y_end = int(car_y1) - 100
                    
                    # Make sure coordinates are within frame bounds
                    if crop_y_start >= 0 and crop_x_start >= 0 and crop_y_end < height and crop_x_end < width:
                        frame[crop_y_start:crop_y_end, crop_x_start:crop_x_end, :] = license_crop
                        
                        # Draw white background for text
                        text_bg_y_start = int(car_y1) - H - 400
                        text_bg_y_end = int(car_y1) - H - 100
                        if text_bg_y_start >= 0 and crop_x_start >= 0 and text_bg_y_end < height and crop_x_end < width:
                            frame[text_bg_y_start:text_bg_y_end, crop_x_start:crop_x_end, :] = (255, 255, 255)
                            
                            # Draw license plate text
                            (text_width, text_height), _ = cv2.getTextSize(
                                plate_number,
                                cv2.FONT_HERSHEY_SIMPLEX,
                                4.3,
                                17,
                            )
                            
                            text_x = int((car_x2 + car_x1 - text_width) / 2)
                            text_y = int(car_y1 - H - 250 + (text_height / 2))
                            
                            if text_y >= 0 and text_x >= 0:
                                cv2.putText(
                                    frame,
                                    plate_number,
                                    (text_x, text_y),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    4.3,
                                    (0, 0, 0),
                                    17,
                                )
                except Exception as e:
                    print(f"[WARN] Error drawing plate for car {car_id}: {e}")

        out.write(frame)

    out.release()
    cap.release()
    print(f"Wrote {args.output}")
    
    # Re-encode for browser compatibility if ffmpeg is available
    print(f"[INFO] Starting video re-encoding for browser compatibility...")
    temp_output = str(Path(args.output).with_suffix('.temp.mp4'))
    try:
        print(f"[INFO] Moving {args.output} to {temp_output}")
        shutil.move(args.output, temp_output)
        print(f"[INFO] Calling reencode_for_browser...")
        ffmpeg_progress = ""
        if args.progress_file:
            ffmpeg_progress = str(Path(args.progress_file).with_name("ffmpeg_progress.txt"))
            Path(ffmpeg_progress).unlink(missing_ok=True)
            write_progress(args.progress_file, "encode", 0, total_frames=int(frame_count),
                           ffmpeg_progress=ffmpeg_progress)
        if reencode_for_browser(temp_output, args.output, video_seconds, ffmpeg_progress):
            # Re-encoding succeeded, remove temp file
            print(f"[INFO] Re-encoding succeeded, cleaning up temp file")
            Path(temp_output).unlink(missing_ok=True)
        else:
            # Re-encoding failed, restore original
            print(f"[WARN] Re-encoding failed, restoring original video")
            shutil.move(temp_output, args.output)
            print(f"[WARN] Using original video (may not play in all browsers)")
    except Exception as e:
        # If anything fails, restore original
        print(f"[ERROR] Exception in re-encoding step: {e}")
        import traceback
        traceback.print_exc()
        if Path(temp_output).exists():
            shutil.move(temp_output, args.output)
        print(f"[WARN] Re-encoding step failed: {e}, using original video")


if __name__ == "__main__":
    main()


