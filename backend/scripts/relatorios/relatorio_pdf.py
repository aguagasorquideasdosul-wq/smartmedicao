from reportlab.pdfgen import canvas
from pdfrw import PdfReader
from pdfrw.buildxobj import pagexobj
from pdfrw.toreportlab import makerl
from reportlab.lib import colors
from .utils_pdf import calcular_aspect_ratio, draw_paragraphcontent, Grafico_consumo, desenhar_retangulo_com_texto
import io
from flask import send_file

def generate_pdf( template_path, apto, mes, 
                titulo, notas, observacoes, titulos_condo, titulos_unidade,
                dados_condo, dados_unidade, image_path, consumo_historico):
    """Gera um PDF preenchendo um template base com dados dinâmicos."""
    template = PdfReader(template_path, decompress=False).pages[0]
    template_obj = pagexobj(template)

    buffer = io.BytesIO()

    can = canvas.Canvas(buffer)
    xobj_name = makerl(can, template_obj)
    can.doForm(xobj_name)

    #titulo principal
    can.setFont("Helvetica-Bold", 10)
    can.drawCentredString(297.7, 680, titulo)

    # Preencher dados do condomínio
    can.setFont("Helvetica-Bold", 7)
    can.drawRightString(500, 757, apto)
    can.drawRightString(500, 723, mes)

    # titulos condomínio
    can.drawCentredString(116.4, 632.33, titulos_condo[0])
    can.drawCentredString(188.6, 632.33, titulos_condo[1])
    can.drawCentredString(261,   632.33, titulos_condo[2])
    can.drawCentredString(333.5, 632.33, titulos_condo[3])
    if len(titulos_condo) > 4:
        can.drawCentredString(406.5, 632.33, titulos_condo[4])
    if len(titulos_condo) > 5:
        can.drawCentredString(479,   632.33, titulos_condo[5])

    # Dados do condomínio
    can.drawCentredString(116.4, 612, dados_condo[0])
    can.drawCentredString(188.6, 612, dados_condo[1])
    can.drawCentredString(261,   612, dados_condo[2])
    can.drawCentredString(333.5, 612, dados_condo[3])
    if len(dados_condo) > 4:
        can.drawCentredString(406.5, 612, dados_condo[4])
    if len(dados_condo) > 5:
        can.drawCentredString(479,   612, dados_condo[5])

    # titulos da unidade
    can.drawCentredString(116.4, 560.83, titulos_unidade[0])
    can.drawCentredString(188.6, 560.83, titulos_unidade[1])
    can.drawCentredString(261,   560.83, titulos_unidade[2])
    can.drawCentredString(333.5, 560.83, titulos_unidade[3])
    if len(titulos_unidade) > 4:
        can.drawCentredString(406.5, 560.83, titulos_unidade[4])
    if len(titulos_unidade) > 5:
        can.drawCentredString(479,   560.83, titulos_unidade[5])

    # Dados da unidade
    can.drawCentredString(116.4, 540.5, dados_unidade[0])
    can.drawCentredString(188.6, 540.5, dados_unidade[1])
    can.drawCentredString(261,   540.5, dados_unidade[2])
    can.drawCentredString(333.5, 540.5, dados_unidade[3])
    if len(dados_unidade) > 4:
        can.drawCentredString(406.5, 540.5, dados_unidade[4])
    if len(dados_unidade) > 5:
        can.drawCentredString(479,   540.5, dados_unidade[5])

    # Notas
    draw_paragraphcontent(can, notas, 371, 495, 142, 200, colors.black, 7, text_align=4)

    # Mensagem
    draw_paragraphcontent(can, observacoes, 304, 308, 205, 300, colors.red, 7, text_align=4)

    # Imagem
    max_width = 215
    max_height = 243

    if image_path is not None:
        aspect_ratio = calcular_aspect_ratio(image_path)

        if aspect_ratio is not None:
            # Ajustar largura e altura proporcionalmente ao limite máximo
            if aspect_ratio > 1:  # Imagem mais larga que alta
                w = min(max_width, max_height * aspect_ratio)
                h = w / aspect_ratio
            else:  # Imagem mais alta que larga
                h = min(max_height, max_width / aspect_ratio)
            w = h * aspect_ratio
            x0 = 188.5 - w / 2
            y0 = 195.5 - h / 2
            can.drawImage(image_path, x0, y0, width=w, height=h, preserveAspectRatio=True)
        else:
            # Imagem não encontrada - pular a inserção da imagem
            pass
    else:
        # Caminho da imagem não fornecido - pular a inserção da imagem
        pass

    # Gráfico
    drawing = Grafico_consumo(consumo_historico)
    drawing.drawOn(can, 79.6, 341.1)

    can.save()
    
    buffer.seek(0)
    return buffer

    #can.save()
    #print(f"[INFO] PDF gerado em: {outfile}")



# def generate_pdf(outfile, template_path, apto, mes, dados_condo, dados_unidade, msg, image_path, consumo_historico):
#     """Gera um PDF preenchendo um template base com dados dinâmicos."""
#     template = PdfReader(template_path, decompress=False).pages[0]
#     template_obj = pagexobj(template)

#     can = canvas.Canvas(outfile)
#     xobj_name = makerl(can, template_obj)
#     can.doForm(xobj_name)

#     # Preencher dados do condomínio
#     can.setFont("Helvetica", 7)
#     can.drawRightString(500, 757, apto)
#     can.drawRightString(500, 723, mes)

#     # Dados do condomínio
#     can.drawCentredString(116.4, 612, dados_condo[0])
#     can.drawCentredString(188.6, 612, dados_condo[1])
#     can.drawCentredString(261, 612, dados_condo[2])
#     can.drawCentredString(333.5, 612, dados_condo[3])
#     can.drawCentredString(406.5, 612, dados_condo[4])
#     can.drawCentredString(479, 612, dados_condo[5])

#     # Dados da unidade
#     can.drawCentredString(116.4, 540.5, dados_unidade[0])
#     can.drawCentredString(188.6, 540.5, dados_unidade[1])
#     can.drawCentredString(261, 540.5, dados_unidade[2])
#     can.drawCentredString(333.5, 540.5, dados_unidade[3])
#     can.drawCentredString(406.5, 540.5, dados_unidade[4])
#     can.drawCentredString(479, 540.5, dados_unidade[5])

#     # Mensagem
#     draw_paragraphcontent(can, msg, 304, 308, 205, 300, colors.red, 7, text_align=4)

#     # Imagem
#     max_width = 215
#     max_height = 243

#     aspect_ratio = calcular_aspect_ratio(image_path)

#     # Ajustar largura e altura proporcionalmente ao limite máximo
#     if aspect_ratio > 1:  # Imagem mais larga que alta
#         w = min(max_width, max_height * aspect_ratio)
#         h = w / aspect_ratio
#     else:  # Imagem mais alta que larga
#         h = min(max_height, max_width / aspect_ratio)
#     w = h * aspect_ratio
#     x0 = 188.5 - w / 2
#     y0 = 195.5 - h / 2
#     can.drawImage(image_path, x0, y0, width=w, height=h, preserveAspectRatio=True)

#     # Gráfico
#     drawing = Grafico_consumo(consumo_historico)
#     drawing.drawOn(can, 79.6, 341.1)

#     can.save()
#     print(f"[INFO] PDF gerado em: {outfile}")

