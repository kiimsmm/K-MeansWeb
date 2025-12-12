async function runClustering() {
    const file = document.getElementById("fileInput").files[0];
    const k = document.getElementById("kValue").value; 
    const resultsContainer = document.getElementById("resultsContainer"); 

    const resultImg = document.getElementById("resultImg");
    const elbowImg = document.getElementById("elbowImg");
    
    resultImg.src = ''; 
    resultImg.alt = '';
    elbowImg.src = '';
    elbowImg.alt = '';
    resultsContainer.style.display = 'none'; 

    if (!file) {
        alert("CSV 파일을 선택하세요!");
        return;
    }

    const kInt = parseInt(k);
    if (isNaN(kInt) || kInt <= 0) {
        alert("K 값(1 이상의 정수)을 입력하세요!");
        return;
    }


    // 로딩 피드백 제공
    const runButton = document.querySelector('button');
    runButton.disabled = true;
    runButton.textContent = "처리 중...";


    const formData = new FormData();
    formData.append("file", file);
    formData.append("k", k);

    try {
        const response = await fetch("/cluster", {
            method: "POST",
            body: formData
        });

        const result = await response.json(); 

        if (response.ok) {
            
            // 1. 클러스터링 이미지 표시
            const img_base64 = result.image; 
            resultImg.src = `data:image/png;base64,${img_base64}`;
            resultImg.alt = `K=${k} 클러스터링 결과`;

            // 2. 엘보우 그래프 표시
            const img_base64_elbow = result.elbow_image; 
            elbowImg.src = `data:image/png;base64,${img_base64_elbow}`;
            elbowImg.alt = `K 값 결정을 위한 엘보우 그래프`;


            // 3. 지표 표시
            document.getElementById("metricK").textContent = k;
            document.getElementById("inertiaValue").textContent = result.inertia.toFixed(2);
            document.getElementById("silhouetteValue").textContent = result.silhouette_score.toFixed(4);

            resultsContainer.style.display = 'block'; 

        } else {
            alert(`클러스터링 실패: ${result.error}`);
            resultImg.alt = '클러스터링 실패';
            elbowImg.alt = '';
            resultsContainer.style.display = 'none';
        }
    } catch (error) {
        alert("서버 통신 중 오류가 발생했습니다: " + error.message);
        resultImg.alt = '통신 오류';
        elbowImg.alt = '';
        resultsContainer.style.display = 'none';
    } finally {
        runButton.disabled = false;
        runButton.textContent = "실행";
    }
}