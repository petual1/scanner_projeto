document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('file-upload');
    const scanBtn = document.getElementById('scan-btn');
    const originalImage = document.getElementById('original-image');
    const scannedImage = document.getElementById('scanned-image');
    const resultText = document.getElementById('result-text');
    const resultsContainer = document.getElementById('results-container');
    const textContainer = document.getElementById('text-container');
    const loader = document.getElementById('loader');

    fileInput.addEventListener('change', () => {
        const file = fileInput.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function(e) {
                originalImage.src = e.target.result;
                resultsContainer.style.display = 'flex';
                textContainer.style.display = 'none';
                scanBtn.style.display = 'block';
            }
            reader.readAsDataURL(file);
        }
    });

    scanBtn.addEventListener('click', async () => {
        const file = fileInput.files[0];
        if (!file) {
            alert("Por favor, selecione um arquivo primeiro.");
            return;
        }

        loader.style.display = 'block';
        scanBtn.disabled = true;
        scanBtn.textContent = 'Processando...';
        resultsContainer.style.display = 'none';
        textContainer.style.display = 'none';

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/scan', { method: 'POST', body: formData });
            if (!response.ok) throw new Error(`Erro na API: ${response.statusText}`);
            
            const data = await response.json();

            if (data.error) throw new Error(data.error);

            originalImage.src = URL.createObjectURL(file); // Recarrega a original para alinhamento
            scannedImage.src = data.image;
            resultText.textContent = data.text || "Nenhum texto detectado.";
            resultsContainer.style.display = 'flex';
            textContainer.style.display = 'block';

        } catch (error) {
            console.error("Erro ao digitalizar:", error);
            alert(`Ocorreu um erro ao processar a imagem: ${error.message}`);
        } finally {
            loader.style.display = 'none';
            scanBtn.disabled = false;
            scanBtn.textContent = 'Digitalizar Documento';
        }
    });
});