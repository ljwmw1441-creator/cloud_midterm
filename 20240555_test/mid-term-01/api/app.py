from flask import Flask, request, jsonify, send_from_directory
from pathlib import Path
import json
import os
import threading

app = Flask(__name__)

# 데이터 파일 경로 설정
DATA_PATH = Path("/app/data/data.json")
DATA_DIR = DATA_PATH.parent

# 데이터 디렉터리 및 파일 생성
DATA_DIR.mkdir(parents=True, exist_ok=True)
if not DATA_PATH.exists():
    DATA_PATH.write_text("[]", encoding="utf-8")

# 파일 접근을 위한 Lock
lock = threading.Lock()

@app.get("/healthz")
def healthz():
    return "ok", 200

# --- [요구사항 구현] ---

@app.get("/api/records")
def get_records():
    """
    저장된 모든 기록을 JSON 형태로 반환합니다.
    """
    try:
        with lock:
            if not DATA_PATH.exists():
                return jsonify([]), 200
            data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Failed to read data: {str(e)}"}), 500

@app.post("/api/records")
def add_record():
    """
    새로운 {height, weight} 기록을 받아 유효성 검사 후 저장합니다.
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400

        height = data.get("height")
        weight = data.get("weight")

        # 유효성 검사
        if not height or not weight:
            return jsonify({"error": "Missing 'height' or 'weight'"}), 400
        
        try:
            height_f = float(height)
            weight_f = float(weight)
            if height_f <= 0 or weight_f <= 0:
                 return jsonify({"error": "Height and weight must be positive numbers"}), 400
        except ValueError:
            return jsonify({"error": "Height and weight must be valid numbers"}), 400
        
        new_record = {"height": height_f, "weight": weight_f}

        # Lock을 사용하여 파일 동시 접근 제어
        with lock:
            current_data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
            current_data.append(new_record)
            DATA_PATH.write_text(json.dumps(current_data, indent=2), encoding="utf-8")
        
        return jsonify(new_record), 201  # 201 Created

    except Exception as e:
        return jsonify({"error": f"Failed to process request: {str(e)}"}), 500

@app.get("/api/download")
def download_json():
    """
    data.json 파일을 'records.json'이라는 이름으로 다운로드합니다.
    """
    try:
        return send_from_directory(
            DATA_DIR,
            DATA_PATH.name,
            as_attachment=True,
            download_name="records.json"  # 테스트 요구사항에 맞춘 파일 이름
        )
    except FileNotFoundError:
        return jsonify({"error": "File not found"}), 404
    except Exception as e:
        return jsonify({"error": f"Failed to download file: {str(e)}"}), 500

# --- [구현 완료] ---

if __name__ == "__main__":
    # 0.0.0.0 호스트와 5000 포트에서 실행
    app.run(host="0.0.0.0", port=5000)