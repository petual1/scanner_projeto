import cv2
import numpy as np
import pytesseract
from flask import Flask, request, jsonify, render_template
import base64
from PIL import Image
import io
import traceback


# --- Configuração Opcional para Windows ---
# Se o Tesseract não estiver no PATH do seu sistema, você precisará descomentar a linha abaixo
# e colocar o caminho para o executável tesseract.exe que você anotou no Passo 0.
pytesseract.pytesseract.tesseract_cmd = r'E:\Tesseract-OCR\tesseract.exe'

app = Flask(__name__)

def process_image(image_stream):
    """Função que processa a imagem para simular um scanner e extrair texto."""
    # Abre a imagem e converte para o formato que o OpenCV entende
    pil_image = Image.open(image_stream).convert('RGB')
    open_cv_image = np.array(pil_image)
    open_cv_image = open_cv_image[:, :, ::-1].copy()

    # 1. Pré-processamento: tons de cinza, desfoque e detecção de bordas
    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 75, 200)

    # 2. Encontrar o contorno da folha
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    doc_contour = None
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            doc_contour = approx
            break

    # 3. Aplicar transformação de perspectiva se um contorno foi encontrado
    if doc_contour is not None:
        pts = doc_contour.reshape(4, 2)
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        (tl, tr, br, bl) = rect
        widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        maxWidth = max(int(widthA), int(widthB))
        heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        maxHeight = max(int(heightA), int(heightB))
        dst = np.array([[0, 0], [maxWidth - 1, 0], [maxWidth - 1, maxHeight - 1], [0, maxHeight - 1]], dtype="float32")
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(open_cv_image, M, (maxWidth, maxHeight))
    else:
        warped = open_cv_image

    # 4. Pós-processamento: converter para um visual limpo de scanner
    warped_gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
    scanned = cv2.adaptiveThreshold(warped_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 10)

    # 5. Extrair texto com Tesseract OCR
    text = pytesseract.image_to_string(scanned, lang='por') # 'por' para Português

    return scanned, text

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/scan', methods=['POST'])
def scan_document():
    if 'file' not in request.files or request.files['file'].filename == '':
        return jsonify({'error': 'Nenhum arquivo enviado'}), 400
    
    file = request.files['file']
    try:
        processed_image, extracted_text = process_image(file.stream)
        _, buffer = cv2.imencode('.jpg', processed_image)
        img_str = base64.b64encode(buffer).decode('utf-8')
        return jsonify({'image': 'data:image/jpeg;base64,' + img_str, 'text': extracted_text})
    except Exception as e:
        traceback.print_exc()  
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)