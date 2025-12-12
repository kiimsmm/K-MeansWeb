import io
import base64
import pandas as pd
from flask import Flask, render_template, request, jsonify

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler 

import chardet

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/cluster", methods=["POST"])
def cluster():
    try:
        # 0) k 값 가져오기 및 검증
        k_str = request.form.get("k")
        if not k_str:
             return jsonify({"error": "K 값이 전송되지 않았습니다."}), 400
        
        try:
             k = int(k_str)
        except ValueError:
             return jsonify({"error": "K 값은 정수여야 합니다."}), 400
        
        if k <= 0:
             return jsonify({"error": "K 값은 1보다 커야 합니다."}), 400


        # --- 1) Read CSV ---
        file = request.files["file"]
        raw = file.read()
        enc = chardet.detect(raw)["encoding"]
        file.stream.seek(0)

        df = pd.read_csv(file, encoding=enc)

        # --- 2) 숫자 컬럼만 추출 ---
        numeric_df = df.select_dtypes(include=["int64", "float64"])

        if numeric_df.shape[1] < 2:
            return jsonify({"error": "최소 2개 이상의 숫자 컬럼이 필요합니다."}), 400

        # --- 3) 결측치 제거 ---
        numeric_df = numeric_df.dropna()

        if numeric_df.shape[0] == 0:
            return jsonify({"error": "결측치 제거 후 데이터가 0개입니다."}), 400

        # --- 4) 첫 두 열만 사용 및 스케일링 ---
        X_df = numeric_df.iloc[:, :2]
        X = X_df.values
        
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # --- 5) 데이터 개수 확인 ---
        if X_scaled.shape[0] < k:
            return jsonify({"error": f"K({k})는 데이터 수({X_scaled.shape[0]})보다 작거나 같아야 합니다."}), 400

        
        # --- 6) Elbow Method 계산 및 그래프 생성 ---
        # K 범위 설정 (데이터 수 또는 최대 10 중 작은 값)
        max_k = min(10, X_scaled.shape[0])
        k_range = range(1, max_k + 1)
        inertia_list = []

        for i in k_range:
            elbow_model = KMeans(n_clusters=i, random_state=42, init='k-means++', n_init=10)
            elbow_model.fit(X_scaled)
            inertia_list.append(elbow_model.inertia_)

        # Elbow 그래프 생성
        plt.figure(figsize=(6, 6))
        plt.plot(k_range, inertia_list, marker='o')
        plt.title("Elbow Method for Optimal K", fontsize=14)
        plt.xlabel("Number of Clusters (K)")
        plt.ylabel("Inertia")
        plt.xticks(k_range)
        plt.grid(True)
        
        # Elbow 이미지 인코딩
        buf_elbow = io.BytesIO()
        plt.savefig(buf_elbow, format="png", dpi=150)
        buf_elbow.seek(0)
        img_base64_elbow = base64.b64encode(buf_elbow.getvalue()).decode("utf-8")
        plt.close() # 그래프 닫기


        # --- 7) KMeans (사용자가 입력한 K로 클러스터링) ---
        model = KMeans(n_clusters=k, random_state=42, init='k-means++', n_init=10)
        labels = model.fit_predict(X_scaled)
        
        # --- 8) 성능 지표 계산 ---
        inertia = model.inertia_
        # K=1일 때는 실루엣 계수 계산 불가 (0.0으로 처리)
        silhouette_avg = silhouette_score(X_scaled, labels) if k > 1 else 0.0


        # --- 9) 클러스터링 그래프 생성 ---
        plt.figure(figsize=(6, 6))
        plt.scatter(X_scaled[:, 0], X_scaled[:, 1], c=labels, s=40)
        
        plt.scatter(model.cluster_centers_[:, 0], model.cluster_centers_[:, 1], 
                    marker='X', s=200, color='red', label='Centroids')
        
        plt.title("K-Means Clustering (Scaled Data)", fontsize=14)
        plt.xlabel(f"Scaled {X_df.columns[0]}")
        plt.ylabel(f"Scaled {X_df.columns[1]}")
        plt.legend()
        plt.grid(True)


        # --- 10) 클러스터링 이미지 인코딩 ---
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150)
        buf.seek(0)
        img_base64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        plt.close()

        # --- 11) JSON 응답 반환 (엘보우 이미지 추가) ---
        return jsonify({
            "image": img_base64, 
            "elbow_image": img_base64_elbow, # <--- 추가
            "inertia": inertia,
            "silhouette_score": silhouette_avg
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)