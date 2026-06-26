"""
server.py — Flask 后端，接收 Chrome 扩展发来的截图，返回热力图 + 指标。

启动：
    cd ~/Desktop/attention-skill
    source venv/bin/activate
    python server.py
"""
import io
import base64

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from PIL import Image

from core import analyze, _load_model


app = Flask(__name__)
CORS(app)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "attention-skill"})


@app.route("/analyze", methods=["POST"])
def analyze_endpoint():
    """
    输入 JSON:  {"image_base64": "iVBORw0KGgo..."}
    输出 JSON:  {
        "heatmap_base64": "...",
        "metrics": {...},
        "image_size": [W, H]
    }
    """
    try:
        data = request.get_json(silent=True) or {}
        b64 = data.get("image_base64", "")

        if not b64:
            return jsonify({"error": "缺少字段 image_base64"}), 400

        if b64.startswith("data:image"):
            b64 = b64.split(",", 1)[1]

        img_bytes = base64.b64decode(b64)
        img = Image.open(io.BytesIO(img_bytes))

        result = analyze(img)
        return jsonify(result)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("[server] 预热模型...")
    _load_model()
    print("[server] 模型已就绪")
    print("[server] 服务启动 → http://localhost:5005")
    print("[server] 健康检查 → http://localhost:5005/health")
    print("[server] 分析接口 → POST http://localhost:5005/analyze")
    app.run(host="127.0.0.1", port=5005, debug=False)
