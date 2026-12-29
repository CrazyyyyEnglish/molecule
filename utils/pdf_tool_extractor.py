
from pathlib import Path
from typing import List, Optional, Union, Tuple
import fitz  # PyMuPDF
from PIL import Image
import io
from concurrent.futures import ThreadPoolExecutor, as_completed

def pdf_to_images_pymupdf(
    pdf_path: Union[str, Path],
    output_dir: Optional[Union[str, Path]] = None,
    dpi: int = 200,
    fmt: str = "png",
    first_page: Optional[int] = None,   # 1-based
    last_page: Optional[int] = None,    # 1-based
    thread_count: int = 1,
    jpeg_quality: int = 90,
    white_bg: bool = True,             # 将透明背景合成白色
) -> List[Path]:
    """
    使用 PyMuPDF 将 PDF 转为图片（默认 200 dpi）。

    参数：
        pdf_path: PDF 文件路径
        output_dir: 输出目录，默认为 <pdf名>_images
        dpi: 渲染分辨率（常用 150~300）
        fmt: 输出格式 'png'/'jpeg'/'webp'...
        first_page, last_page: 页范围（1-based），默认全量
        thread_count: 并行保存的线程数
        jpeg_quality: 保存 JPEG/WebP 的质量（1~100）
        white_bg: 若页面含透明像素，是否合成白色背景
    返回：
        List[Path]: 生成图片路径列表（按页序）。
    """
    pdf_path = Path(pdf_path).expanduser().resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if output_dir is None:
        output_dir = pdf_path.with_name(f"{pdf_path.stem}_images")
    output_dir = Path(output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    fmt = fmt.lower()
    if fmt not in {"png", "jpeg", "jpg", "webp", "tiff", "bmp"}:
        raise ValueError(f"Unsupported format: {fmt}")

    # 打开文档
    doc = fitz.open(pdf_path)

    # 页范围处理（PyMuPDF 0-based）
    start_i = 0 if first_page is None else max(0, first_page - 1)
    end_i = doc.page_count - 1 if last_page is None else min(doc.page_count - 1, last_page - 1)
    if start_i > end_i:
        doc.close()
        raise ValueError("Invalid page range.")

    # dpi -> 缩放矩阵（72 dpi 为 1.0）
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    # 预先生成所有页面的像素数据（bytes），以减少线程内对象竞争
    tasks: List[Tuple[int, bytes]] = []
    for i in range(start_i, end_i + 1):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=mat, alpha=True)  # alpha=True 保留透明
        img_bytes = pix.tobytes("png")  # 先用 PNG bytes 暂存，后续再转指定格式
        tasks.append((i + 1, img_bytes))  # 存 1-based 页号
    doc.close()

    # 命名位宽
    width_digits = max(4, len(str(end_i + 1)))

    def save_one(task: Tuple[int, bytes]) -> Path:
        page_num, png_bytes = task
        # 用 Pillow 统一处理格式与质量、背景
        im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        if white_bg:
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])  # alpha 合成
            out_img = bg
        else:
            out_img = im if fmt == "png" else im.convert("RGB")

        out_name = f"page_{page_num:0{width_digits}d}.{('jpg' if fmt=='jpeg' else fmt)}"
        out_path = output_dir / out_name

        save_params = {}
        if fmt in {"jpeg", "jpg"}:
            save_params.update({"quality": jpeg_quality, "optimize": True})
        elif fmt == "webp":
            save_params.update({"quality": jpeg_quality, "method": 6})
        elif fmt == "tiff":
            save_params.update({"compression": "tiff_lzw"})

        out_img.save(out_path, format="PNG" if fmt == "png" else fmt.upper(), **save_params)
        return out_path

    if thread_count > 1:
        results: List[Path] = []
        with ThreadPoolExecutor(max_workers=thread_count) as ex:
            futs = [ex.submit(save_one, t) for t in tasks]
            for f in as_completed(futs):
                results.append(f.result())
        # 由于 as_completed 可能乱序，按文件名排序
        results.sort()
        return results
    else:
        return [save_one(t) for t in tasks]


if __name__ == "__main__":
    # 使用示例
    imgs = pdf_to_images_pymupdf("./data/test_image_extraction.pdf",
                                 output_dir="./tmp/test_image_extraction_v1", dpi=200)  # 默认200dpi
    print("\n".join(map(str, imgs)))