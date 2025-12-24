import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sv_ttk
import sqlite3
from datetime import datetime

# PDF dışa aktarma için gerekli kütüphaneler
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- VERİTABANI İŞLEMLERİ ---
def veritabani_kur():
    conn = sqlite3.connect("sirket.db")
    cursor = conn.cursor()
    
    # Personel tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS personeller (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            departman TEXT
        )
    """)
    
    # Hareket (Giriş/Çıkış) tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hareketler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            personel_id INTEGER,
            islem_tipi TEXT,
            tarih_saat TEXT,
            FOREIGN KEY(personel_id) REFERENCES personeller(id)
        )
    """)
    conn.commit()
    conn.close()

# --- UYGULAMA ARAYÜZÜ ---
class PersonelTakipUygulamasi:
    def __init__(self, root):
        self.root = root
        self.root.title("Personel Takip Sistemi (Alp Arslan)")

        # Pencereyi ekranın ortasında başlatma
        window_width = 700
        window_height = 700

        # Ekran boyutlarını al
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # Pencereyi ortalamak için pozisyonu hesapla
        position_x = int((screen_width / 2) - (window_width / 2))
        position_y = int((screen_height / 2) - (window_height / 2))

        self.root.geometry(f"{window_width}x{window_height}+{position_x}+{position_y}")
        # Koyu temayı uygula
        sv_ttk.set_theme("dark")
        
        # Sekme (Tab) yapısı  
        self.tab_control = ttk.Notebook(root)
        
        self.tab_islem = ttk.Frame(self.tab_control)
        self.tab_yonetim = ttk.Frame(self.tab_control)
        self.tab_rapor = ttk.Frame(self.tab_control)
        
        self.tab_control.add(self.tab_islem, text='Giriş/Çıkış İşlemleri')
        self.tab_control.add(self.tab_yonetim, text='Personel Yönetimi')     
        self.tab_control.add(self.tab_rapor, text='Raporlar')
        self.tab_control.pack(expand=1, fill="both")

        self.arayuz_islem()
        self.arayuz_yonetim()
        self.arayuz_rapor()

        # Sıralama durumunu takip etmek için
        self.sort_state = {}

    # --- SEKME 1: GİRİŞ / ÇIKIŞ ---
    def arayuz_islem(self):
        lbl = ttk.Label(self.tab_islem, text="Personel Seçiniz:", font=("Arial", 12))
        lbl.pack(pady=20)

        self.combo_personel = ttk.Combobox(self.tab_islem, state="readonly", width=30)
        self.combo_personel.pack(pady=10)
        self.personel_listesini_guncelle()

        btn_giris = ttk.Button(self.tab_islem, text="GİRİŞ YAP", command=lambda: self.hareket_ekle("Giriş"), style="Accent.TButton")
        btn_giris.pack(pady=10, fill='x', padx=50)

        btn_cikis = ttk.Button(self.tab_islem, text="ÇIKIŞ YAP", command=lambda: self.hareket_ekle("Çıkış"))
        btn_cikis.pack(pady=10, fill='x', padx=50)

    # --- SEKME 2: PERSONEL YÖNETİMİ (EKLE/SİL) ---
    def arayuz_yonetim(self):
        frame_form = ttk.Frame(self.tab_yonetim)
        frame_form.pack(pady=10)

        ttk.Label(frame_form, text="Ad Soyad:").grid(row=0, column=0, padx=5)
        self.entry_ad = ttk.Entry(frame_form)
        self.entry_ad.grid(row=0, column=1, padx=5)

        ttk.Label(frame_form, text="Departman:").grid(row=0, column=2, padx=5)
        self.entry_dept = ttk.Entry(frame_form)
        self.entry_dept.grid(row=0, column=3, padx=5)

        btn_ekle = ttk.Button(frame_form, text="Personel Ekle", command=self.personel_ekle)
        btn_ekle.grid(row=0, column=4, padx=10)

        # Personel Listesi Tablosu
        self.tree_personel = ttk.Treeview(self.tab_yonetim, columns=("ID", "Ad Soyad", "Departman"), show='headings')
        
        # Sütun başlıklarına sıralama komutları ekle
        for col in self.tree_personel['columns']:
            self.tree_personel.heading(col, text=col, command=lambda _col=col: self.treeview_sort_column(self.tree_personel, _col, False))

        self.tree_personel.pack(fill="both", expand=True, padx=10, pady=10)

        # Yönetim sekmesi için buton çerçevesi
        btn_frame_yonetim = ttk.Frame(self.tab_yonetim)
        btn_frame_yonetim.pack(pady=5)

        btn_duzenle = ttk.Button(btn_frame_yonetim, text="Seçili Personeli Düzenle", command=self.personel_duzenle_penceresi_ac)
        btn_duzenle.pack(side="left", padx=5)

        btn_sil = ttk.Button(btn_frame_yonetim, text="Seçili Personeli Sil", command=self.personel_sil)
        btn_sil.pack(side="left", padx=5)

        # Düzenlemek için çift tıklama olayı
        self.tree_personel.bind("<Double-1>", self.personel_duzenle_penceresi_ac)
        
        self.personel_tablosunu_guncelle()

    # --- SEKME 3: RAPORLAR ---
    def arayuz_rapor(self):
        # Raporlar sekmesi için buton çerçevesi
        btn_frame_rapor = ttk.Frame(self.tab_rapor)
        btn_frame_rapor.pack(pady=10, padx=10, fill='x')

        btn_yenile = ttk.Button(btn_frame_rapor, text="Raporları Yenile", command=self.tum_raporlari_guncelle)
        btn_yenile.pack(side="left", padx=5)

        btn_pdf = ttk.Button(btn_frame_rapor, text="PDF Olarak Dışarı Aktar", command=self.pdf_disa_aktar)
        btn_pdf.pack(side="left", padx=5)

        # Çerçevelerle daha düzenli bir görünüm
        frame_toplam_sure = ttk.LabelFrame(self.tab_rapor, text="Personel Toplam Çalışma Süreleri", style="Card.TFrame")
        frame_toplam_sure.pack(fill="x", expand=True, padx=10, pady=5)

        frame_hareketler = ttk.LabelFrame(self.tab_rapor, text="Tüm Hareket Kayıtları", style="Card.TFrame")
        frame_hareketler.pack(fill="both", expand=True, padx=10, pady=5)

        # Yeni: Toplam Süre Tablosu
        self.tree_toplam_sure = ttk.Treeview(frame_toplam_sure, columns=("Personel", "Toplam Süre"), show='headings')
        self.tree_toplam_sure.pack(fill="both", expand=True, padx=5, pady=5)

        # Hareket Raporu için Kaydırma Çubuğu
        scrollbar_rapor = ttk.Scrollbar(frame_hareketler, orient="vertical")

        # Mevcut: Hareket Raporu Tablosu
        self.tree_rapor = ttk.Treeview(frame_hareketler, columns=("Personel", "İşlem", "Zaman"), show='headings', yscrollcommand=scrollbar_rapor.set)

        # Kaydırma çubuğunu yapılandır
        scrollbar_rapor.config(command=self.tree_rapor.yview)

        # Sütun başlıklarına sıralama komutları ekle
        for col in self.tree_toplam_sure['columns']:
            self.tree_toplam_sure.heading(col, text=col, command=lambda _col=col: self.treeview_sort_column(self.tree_toplam_sure, _col, False))
        for col in self.tree_rapor['columns']:
            self.tree_rapor.heading(col, text=col, command=lambda _col=col: self.treeview_sort_column(self.tree_rapor, _col, False))

        # Bileşenleri yerleştir
        scrollbar_rapor.pack(side="right", fill="y")
        self.tree_rapor.pack(side="left", fill="both", expand=True)
        
        self.tum_raporlari_guncelle()

    def tum_raporlari_guncelle(self):
        self.raporu_guncelle()
        self.toplam_sureleri_hesapla_ve_goster()

    def treeview_sort_column(self, tv, col, reverse):
        """Treeview sütununu sıralamak için genel fonksiyon"""
        # Mevcut sıralama durumunu kontrol et
        key = (tv, col)
        last_reverse = self.sort_state.get(key, None)

        if last_reverse is None:
            # İlk tıklama, varsayılan sıralama
            reverse = False
        else:
            # Tekrar tıklama, yönü ters çevir
            reverse = not last_reverse
        
        self.sort_state[key] = reverse

        # Sütun verilerini al
        l = [(tv.set(k, col), k) for k in tv.get_children('')]
        
        # Verileri sırala
        l.sort(reverse=reverse)

        # Sıralanmış verileri yeniden yerleştir
        for index, (val, k) in enumerate(l):
            tv.move(k, '', index)

    def pdf_disa_aktar(self):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Dosyaları", "*.pdf"), ("Tüm Dosyalar", "*.*")],
            title="Raporu PDF Olarak Kaydet",
            initialfile="Personel_Raporu.pdf"
        )

        if not filepath:
            return # Kullanıcı iptal etti

        try:
            doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=18)
            elements = []
            styles = getSampleStyleSheet()

            # --- Türkçe Karakterler için Font Kaydı ---
            try:
                pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
                pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', 'DejaVuSans-Bold.ttf'))
            except Exception as e:
                messagebox.showerror("Font Hatası", "PDF oluşturmak için 'DejaVuSans.ttf' ve 'DejaVuSans-Bold.ttf' font dosyaları bulunamadı.\nLütfen bu dosyaları script ile aynı dizine koyun.")
                return

            # Stil şablonlarını yeni fontlarla güncelle
            styles['h1'].fontName = 'DejaVuSans-Bold'
            styles['h2'].fontName = 'DejaVuSans-Bold'
            styles['Normal'].fontName = 'DejaVuSans'
            
            # Ana Başlık
            elements.append(Paragraph("Personel Takip Raporu", styles['h1']))
            elements.append(Spacer(1, 0.2*72)) # 0.2 inch boşluk

            # --- Toplam Çalışma Süreleri Tablosu ---
            elements.append(Paragraph("Personel Toplam Çalışma Süreleri", styles['h2']))
            
            # Treeview'den verileri al
            sure_headings = [self.tree_toplam_sure.heading(col)["text"] for col in self.tree_toplam_sure['columns']]
            sure_data = [sure_headings] + [self.tree_toplam_sure.item(item)['values'] for item in self.tree_toplam_sure.get_children('')]
            
            sure_table = Table(sure_data, colWidths=[doc.width/2.0]*2)
            sure_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'DejaVuSans-Bold'), # Başlık fontu
                ('FONTNAME', (0,1), (-1,-1), 'DejaVuSans'),    # İçerik fontu
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                ('GRID', (0,0), (-1,-1), 1, colors.black)
            ]))
            elements.append(sure_table)
            elements.append(Spacer(1, 0.4*72))

            # --- Tüm Hareket Kayıtları Tablosu ---
            elements.append(Paragraph("Tüm Hareket Kayıtları", styles['h2']))

            hareket_headings = [self.tree_rapor.heading(col)["text"] for col in self.tree_rapor['columns']]
            hareket_data = [hareket_headings] + [self.tree_rapor.item(item)['values'] for item in self.tree_rapor.get_children('')]

            hareket_table = Table(hareket_data, colWidths=[doc.width/3.0]*3)
            hareket_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'DejaVuSans-Bold'), # Başlık fontu
                ('FONTNAME', (0,1), (-1,-1), 'DejaVuSans'),    # İçerik fontu
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                ('GRID', (0,0), (-1,-1), 1, colors.black)
            ]))
            elements.append(hareket_table)

            # PDF'i oluştur
            doc.build(elements)
            messagebox.showinfo("Başarılı", f"Rapor başarıyla '{filepath}' olarak kaydedildi.")

        except Exception as e:
            messagebox.showerror("Hata", f"PDF oluşturulurken bir hata oluştu:\n{e}")

    # --- FONKSİYONLAR ---
    def personel_ekle(self):
        ad = self.entry_ad.get()
        dept = self.entry_dept.get()
        if ad and dept:
            conn = sqlite3.connect("sirket.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO personeller (ad_soyad, departman) VALUES (?, ?)", (ad, dept))
            conn.commit()
            conn.close()
            messagebox.showinfo("Başarılı", "Personel Eklendi!")
            self.entry_ad.delete(0, tk.END)
            self.entry_dept.delete(0, tk.END)
            self.personel_listesini_guncelle()
            self.personel_tablosunu_guncelle()
        else:
            messagebox.showwarning("Uyarı", "Lütfen tüm alanları doldurun.")

    def personel_duzenle_penceresi_ac(self, event=None):
        """Düzenleme için yeni bir pencere açar. Hem buton hem de çift tıklama ile tetiklenir."""
        secili = self.tree_personel.selection()
        if not secili:
            messagebox.showwarning("Uyarı", "Düzenlenecek personeli listeden seçin.")
            return

        # Seçili personelin mevcut bilgilerini al
        personel_degerleri = self.tree_personel.item(secili)['values']
        personel_id, mevcut_ad, mevcut_dept = personel_degerleri

        # Yeni bir Toplevel penceresi oluştur
        self.edit_window = tk.Toplevel(self.root)
        self.edit_window.title("Personel Bilgilerini Düzenle")
        self.edit_window.geometry("350x150")
        self.edit_window.transient(self.root) # Ana pencerenin üzerinde kalmasını sağlar
        self.edit_window.grab_set() # Diğer pencerelerle etkileşimi engeller

        # Form elemanları
        frame = ttk.Frame(self.edit_window, padding="10")
        frame.pack(expand=True, fill="both")

        ttk.Label(frame, text="Ad Soyad:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        entry_ad_edit = ttk.Entry(frame, width=30)
        entry_ad_edit.grid(row=0, column=1, padx=5, pady=5)
        entry_ad_edit.insert(0, mevcut_ad)

        ttk.Label(frame, text="Departman:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        entry_dept_edit = ttk.Entry(frame, width=30)
        entry_dept_edit.grid(row=1, column=1, padx=5, pady=5)
        entry_dept_edit.insert(0, mevcut_dept)

        # Kaydet butonu
        btn_kaydet = ttk.Button(
            frame, 
            text="Kaydet", 
            command=lambda: self.personel_guncelle(
                personel_id, 
                entry_ad_edit.get(), 
                entry_dept_edit.get()
            )
        )
        btn_kaydet.grid(row=2, column=1, padx=5, pady=10, sticky="e")

    def personel_guncelle(self, personel_id, yeni_ad, yeni_dept):
        """Veritabanındaki personel kaydını günceller."""
        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE personeller SET ad_soyad = ?, departman = ? WHERE id = ?", (yeni_ad, yeni_dept, personel_id))
        conn.commit()
        conn.close()

        messagebox.showinfo("Başarılı", "Personel bilgileri güncellendi.")
        self.edit_window.destroy() # Düzenleme penceresini kapat
        
        # Tüm tabloları ve listeleri yenile
        self.personel_listesini_guncelle()
        self.personel_tablosunu_guncelle()
        self.tum_raporlari_guncelle()

    def personel_sil(self):
        secili = self.tree_personel.selection()
        if secili:
            # Seçili personelin bilgilerini al
            personel_degerleri = self.tree_personel.item(secili)['values']
            personel_id = personel_degerleri[0]
            personel_ad = personel_degerleri[1]

            # Onay mesajı göster
            onay = messagebox.askyesno(
                "Silme Onayı", 
                f"'{personel_ad}' adlı personeli kalıcı olarak silmek istediğinizden emin misiniz?\n\nBu personele ait tüm giriş/çıkış kayıtları da silinecektir."
            )

            if onay: # Kullanıcı "Evet" derse
                conn = sqlite3.connect("sirket.db")
                cursor = conn.cursor()
                # Önce ilişkili hareket kayıtlarını sil
                cursor.execute("DELETE FROM hareketler WHERE personel_id=?", (personel_id,))
                # Sonra personeli sil
                cursor.execute("DELETE FROM personeller WHERE id=?", (personel_id,))
                conn.commit()
                conn.close()
                messagebox.showinfo("Bilgi", f"'{personel_ad}' adlı personel ve tüm kayıtları silindi.")
                self.personel_listesini_guncelle()
                self.personel_tablosunu_guncelle()
                self.tum_raporlari_guncelle() # Raporları da güncelle
        else:
            messagebox.showwarning("Uyarı", "Silinecek personeli listeden seçin.")

    def personel_listesini_guncelle(self):
        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, ad_soyad FROM personeller")
        veriler = cursor.fetchall()
        conn.close()
        
        # Combobox için veriyi hazırla: "ID - Ad Soyad" formatında
        self.personel_dict = {f"{v[0]} - {v[1]}": v[0] for v in veriler}
        self.combo_personel['values'] = list(self.personel_dict.keys())

    def personel_tablosunu_guncelle(self):
        for i in self.tree_personel.get_children():
            self.tree_personel.delete(i)
            
        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM personeller")
        for row in cursor.fetchall():
            self.tree_personel.insert("", tk.END, values=row)
        conn.close()

    def hareket_ekle(self, islem_tipi):
        secilen_text = self.combo_personel.get()
        if not secilen_text:
            messagebox.showwarning("Uyarı", "Lütfen bir personel seçin.")
            return

        p_id = self.personel_dict[secilen_text]
        
        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        
        # Personelin son hareketini kontrol et
        cursor.execute("SELECT islem_tipi FROM hareketler WHERE personel_id = ? ORDER BY tarih_saat DESC LIMIT 1", (p_id,))
        son_hareket_sorgu = cursor.fetchone()
        son_hareket = son_hareket_sorgu[0] if son_hareket_sorgu else None

        # Mantık kontrolü
        if son_hareket == "Giriş" and islem_tipi == "Giriş":
            messagebox.showerror("Hata", f"'{secilen_text}' adlı personel zaten içeride. Tekrar giriş yapılamaz.")
            conn.close()
            return
        
        if son_hareket != "Giriş" and islem_tipi == "Çıkış":
            messagebox.showerror("Hata", f"'{secilen_text}' adlı personel zaten dışarıda veya hiç giriş yapmamış. Çıkış yapılamaz.")
            conn.close()
            return

        # İşlem geçerliyse kaydet
        zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO hareketler (personel_id, islem_tipi, tarih_saat) VALUES (?, ?, ?)", 
                       (p_id, islem_tipi, zaman))
        conn.commit()
        conn.close()
        messagebox.showinfo("İşlem Başarılı", f"{secilen_text} için {islem_tipi} saati kaydedildi.")
        self.tum_raporlari_guncelle()

    def raporu_guncelle(self):
        for i in self.tree_rapor.get_children():
            self.tree_rapor.delete(i)
            
        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        # Join işlemi ile ID yerine İsim gösteriyoruz
        cursor.execute("""
            SELECT p.ad_soyad, h.islem_tipi, h.tarih_saat 
            FROM hareketler h 
            JOIN personeller p ON h.personel_id = p.id
            ORDER BY h.tarih_saat DESC
        """)
        for row in cursor.fetchall():
            self.tree_rapor.insert("", tk.END, values=row)
        conn.close()

    def toplam_sureleri_hesapla_ve_goster(self):
        for i in self.tree_toplam_sure.get_children():
            self.tree_toplam_sure.delete(i)

        conn = sqlite3.connect("sirket.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, ad_soyad FROM personeller")
        personeller = cursor.fetchall()

        for p_id, ad_soyad in personeller:
            cursor.execute("""
                SELECT islem_tipi, tarih_saat FROM hareketler 
                WHERE personel_id = ? ORDER BY tarih_saat ASC
            """, (p_id,))
            
            hareketler = cursor.fetchall()
            toplam_saniye = 0
            giris_saati = None

            for islem, zaman_str in hareketler:
                zaman_obj = datetime.strptime(zaman_str, "%Y-%m-%d %H:%M:%S")
                if islem == "Giriş":
                    if giris_saati is None: # Eğer zaten içeride değilse
                        giris_saati = zaman_obj
                elif islem == "Çıkış":
                    if giris_saati is not None: # Eğer bir giriş yapılmışsa
                        fark = zaman_obj - giris_saati
                        toplam_saniye += fark.total_seconds()
                        giris_saati = None # Çıkış yapıldığı için sıfırla
            
            # Saniyeyi okunabilir formata çevir
            saat = int(toplam_saniye // 3600)
            dakika = int((toplam_saniye % 3600) // 60)
            saniye = int(toplam_saniye % 60)
            
            okunabilir_sure = f"{saat:02d} saat {dakika:02d} dakika {saniye:02d} saniye"
            
            self.tree_toplam_sure.insert("", tk.END, values=(ad_soyad, okunabilir_sure))

        conn.close()


# --- ÇALIŞTIRMA ---
if __name__ == "__main__":
    veritabani_kur()
    root = tk.Tk()
    app = PersonelTakipUygulamasi(root)
    root.mainloop()