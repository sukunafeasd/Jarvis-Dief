"""Texto em imagens: leitor do proprio Windows, com Tesseract quando instalado."""
import asyncio
import os
from pathlib import Path


def tesseract():
    import shutil
    found=shutil.which('tesseract')
    if found:return found
    path=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tesseract-OCR'/'tesseract.exe'
    return str(path) if path.is_file() else None


def windows_languages():
    if os.name!='nt':return []
    try:
        from winrt.windows.media.ocr import OcrEngine
        return [item.language_tag for item in OcrEngine.available_recognizer_languages]
    except (ImportError,OSError):return []


def available():return bool(windows_languages() or tesseract())


async def _windows(image):
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapPixelFormat,SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter
    limit=OcrEngine.max_image_dimension;image_width=image.width
    if max(image.size)>limit:image=image.copy();image.thumbnail((limit,limit))
    picture=image.convert('RGBA');writer=DataWriter();writer.write_bytes(picture.tobytes('raw','BGRA'))
    bitmap=SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(),BitmapPixelFormat.BGRA8,picture.width,picture.height)
    engine=None
    for tag in ('pt-BR','pt-PT','en-US'):
        language=Language(tag)
        if OcrEngine.is_language_supported(language):engine=OcrEngine.try_create_from_language(language);break
    engine=engine or OcrEngine.try_create_from_user_profile_languages()
    if engine is None:raise ValueError('O Windows não tem nenhum idioma de leitura instalado. Adicione Português em Configurações > Hora e idioma.')
    result=await engine.recognize_async(bitmap);factor=image_width/picture.width;rows=[]
    for line in result.lines:
        boxes=[word.bounding_rect for word in line.words]
        if boxes:
            x,y=min(b.x for b in boxes),min(b.y for b in boxes);rows.append((line.text,tuple(round(v*factor) for v in (x,y,max(b.x+b.width for b in boxes)-x,max(b.y+b.height for b in boxes)-y))))
    return rows


def read(image,timeout=30):
    """Texto da imagem, linha a linha."""
    if image.width*image.height>40_000_000:raise ValueError('Imagem acima do limite de pixels.')
    if windows_languages():return '\n'.join(text for text,_ in asyncio.run(asyncio.wait_for(_windows(image),timeout)))
    engine=tesseract()
    if engine:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd=engine;return pytesseract.image_to_string(image,lang='por+eng',timeout=timeout)
    raise ValueError('Este computador não tem um leitor de texto em imagens. No Windows 10 ou 11, adicione um idioma em Configurações > Hora e idioma.')


def lines(image,timeout=8):
    """[(texto, (x, y, largura, altura))] em pixels da imagem."""
    if windows_languages():return asyncio.run(asyncio.wait_for(_windows(image),timeout))
    engine=tesseract()
    if not engine:return []
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd=engine;data=pytesseract.image_to_data(image,lang='por+eng',timeout=timeout,output_type=pytesseract.Output.DICT);rows={}
    for index,word in enumerate(data['text']):
        if not word.strip() or float(data['conf'][index])<40:continue
        x,y,w,h=(data[key][index] for key in ('left','top','width','height'));rows.setdefault(tuple(data[key][index] for key in ('block_num','par_num','line_num')),[]).append((word,x,y,x+w,y+h))
    return [(' '.join(item[0] for item in words),(min(i[1] for i in words),min(i[2] for i in words),max(i[3] for i in words)-min(i[1] for i in words),max(i[4] for i in words)-min(i[2] for i in words))) for words in rows.values()]
