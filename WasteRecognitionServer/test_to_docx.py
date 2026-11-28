import os
import math
from docx import Document
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_margins(cell, top=100, bottom=100, left=100, right=100):
    """Mengatur padding sel agar grid gambar terlihat proporsional."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_border_none(cell):
    """Menghilangkan border agar grid gambar terlihat bersih saat di-copy ke Google Docs."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        b = OxmlElement(f'w:{border_name}')
        b.set(qn('w:val'), 'none')
        tcBorders.append(b)
    tcPr.append(tcBorders)

def create_5_column_image_grid(dataset_path, output_docx="grid_5kolom_dataset.docx"):
    doc = Document()
    
    # --- PENGATURAN MARGIN HALAMAN (4cm Kiri-Atas, 3cm Kanan-Bawah) ---
    for section in doc.sections:
        section.top_margin = Cm(4.0)
        section.left_margin = Cm(4.0)
        section.bottom_margin = Cm(3.0)
        section.right_margin = Cm(3.0)
        
        # Hitung lebar area cetak bersih (A4 standar lebar 21 cm)
        # 21cm - 4cm (kiri) - 3cm (kanan) = 14 cm area bersih untuk tabel
        page_width_cm = 14.0 

    # Ambil daftar folder label
    label_folders = [f for f in os.listdir(dataset_path) if os.path.isdir(os.path.join(dataset_path, f))]
    label_folders.sort()
    
    for folder_name in label_folders:
        parts = folder_name.split(' ', 1)
        label_code = parts[0]
        nama_label = parts[1] if len(parts) > 1 else ""
        
        try:
            label_display = str(int(label_code))
        except ValueError:
            label_display = label_code
            
        folder_path = os.path.join(dataset_path, folder_name)
        valid_extensions = ('.jpg', '.jpeg', '.png', '.bmp')
        images = [img for img in os.listdir(folder_path) if img.lower().endswith(valid_extensions)]
        images.sort()
        
        if not images:
            continue
            
        # Judul Kelompok Label
        heading = doc.add_paragraph()
        run_heading = heading.add_run(f"Kelompok Label {label_display}: {nama_label.upper()}")
        run_heading.font.name = 'Arial'
        run_heading.font.size = Pt(11)
        run_heading.font.bold = True
        heading.paragraph_format.space_before = Pt(14)
        heading.paragraph_format.space_after = Pt(6)
        
        # --- LOGIKA GRID 5 KOLOM ---
        num_cols = 5
        num_rows = math.ceil(len(images) / num_cols)
        
        table = doc.add_table(rows=num_rows, cols=num_cols)
        table.autofit = False
        
        # Bagi rata lebar kolom berdasarkan sisa area cetak (14 cm / 5 kolom = ~2.8 cm per kolom)
        col_width_cm = Cm(page_width_cm / num_cols)
        # Ukuran lebar gambar di dalam sel (dibuat sedikit lebih kecil dari lebar kolom agar ada jarak aman)
        image_width_cm = Cm((page_width_cm / num_cols) - 0.3)
        
        for row in table.rows:
            for cell in row.cells:
                cell.width = col_width_cm
                set_cell_margins(cell, top=80, bottom=120, left=40, right=40)
                set_cell_border_none(cell)
                
        # Distribusikan gambar ke dalam grid 5 kolom
        for index, img_name in enumerate(images):
            row_idx = index // num_cols
            col_idx = index % num_cols
            cell = table.cell(row_idx, col_idx)
            
            img_path = os.path.join(folder_path, img_name)
            p = cell.paragraphs[0]
            p.alignment = 1 # Rata tengah (Center)
            
            # 1. Masukkan Gambar
            run_img = p.add_run()
            try:
                run_img.add_picture(img_path, width=image_width_cm)
            except Exception:
                run_img.text = "[Gambar Error]\n"
                
            # 2. Detail Teks di Bawah Gambar
            p.add_run("\n") # Baris baru pemisah gambar dan teks
            run_text = p.add_run(f"{img_name}\nNomor Label: {int(label_display) - 1}")
            run_text.font.name = 'Arial'
            run_text.font.size = Pt(8.0) # Font ukuran 8 agar teks tetap ringkas dalam satu kotak grid
            
        # Jeda antar-kelompok label
        p_space = doc.add_paragraph()
        p_space.paragraph_format.space_before = Pt(8)

    doc.save(output_docx)
    print(f"Sukses! Grid 5 kolom dengan aturan margin baru disimpan di: {output_docx}")

# --- Cara Penggunaan ---
path_dataset_anda = "dataset/test"
create_5_column_image_grid(path_dataset_anda)