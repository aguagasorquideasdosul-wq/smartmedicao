import cv2
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.graphics.shapes import Drawing, String, Rect
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.lib import colors

def calcular_aspect_ratio(image_path):
    """Calcula a razão de aspecto de uma imagem."""
    img = cv2.imread(image_path)
    if img is None:
        return None  # Imagem não encontrada
    altura, largura, _ = img.shape
    return largura / altura

def draw_paragraphcontent(canvas, msg, x, y, max_width, max_height, color, fontsize, text_align):
    """Desenha um parágrafo de texto no canvas."""
    message_style = ParagraphStyle('Normal', textColor=color, fontSize=fontsize, alignment=text_align)
    message = Paragraph(msg, style=message_style)
    w, h = message.wrap(max_width, max_height)
    message.drawOn(canvas, x, y - h)

def Grafico_consumo(dados):
    """
    Gera um gráfico de barras com o histórico de consumo.
    :param dados: Lista de dicionários com os meses e consumos, ex.: [{"mes": "2023-03", "consumo": 12.5}, ...]
    """
    # Extrair os meses e os consumos da nova estrutura
    meses = [item["mes"] for item in dados]
    consumos = [float(item["consumo"]) for item in dados]

    # Configuração do gráfico
    drawing = Drawing(280, 150)
    drawing.add(Rect(0, 0, 280, 170, fillColor=colors.lavender))

    bc = VerticalBarChart()
    bc.x = 20
    bc.y = 20
    bc.height = 125
    bc.width = 250
    bc.data = [consumos]  # O gráfico espera uma lista de listas
    bc.strokeColor = colors.black
    bc.barSpacing = 2.5
    bc.valueAxis.valueMin = 0
    if consumos:
        max_consumo = max(consumos)
        bc.valueAxis.valueMax = max_consumo + 5
        bc.valueAxis.valueStep = max(1, (max_consumo + 5) // 10)  # Ajustar step baseado no máximo
    else:
        bc.valueAxis.valueMax = 10
        bc.valueAxis.valueStep = 1
    bc.categoryAxis.categoryNames = meses
    bc.bars[0].fillColor = colors.aquamarine

    # Adicionar título
    titulo = String(140, 174, 'Histórico de Consumo', fontSize=10, fontName='Helvetica-Bold', textAnchor='middle')
    drawing.add(bc)
    drawing.add(titulo)

    # Adicionar os valores do eixo y dentro de cada barra
    for i, valor in enumerate(consumos):
        x_texto = bc.x + i * (bc.width / len(consumos)) + (bc.width / len(consumos)) / 2
        if bc.valueAxis.valueMax > 0:
            y_texto = bc.y + valor * (bc.height / bc.valueAxis.valueMax) + 5
        else:
            y_texto = bc.y + 5
        texto = String(x_texto, y_texto, f"{valor:.1f}", textAnchor="middle")
        drawing.add(texto)

    return drawing


def desenhar_retangulo_com_texto(can, x, y, largura, altura, texto, cor_fundo=colors.lightgrey, cor_borda=colors.black, cor_texto=colors.black, fonte="Helvetica", tamanho_fonte=10):
    """
    Desenha um retângulo com borda, cor de fundo e texto centralizado dentro dele.
    :param can: Objeto canvas do ReportLab.
    :param x: Coordenada X do canto inferior esquerdo do retângulo.
    :param y: Coordenada Y do canto inferior esquerdo do retângulo.
    :param largura: Largura do retângulo.
    :param altura: Altura do retângulo.
    :param texto: Texto a ser exibido dentro do retângulo.
    :param cor_fundo: Cor de fundo do retângulo.
    :param cor_borda: Cor da borda do retângulo.
    :param cor_texto: Cor do texto.
    :param fonte: Fonte do texto.
    :param tamanho_fonte: Tamanho da fonte do texto.
    """
    # Desenhar o fundo do retângulo
    can.setFillColor(cor_fundo)
    can.setStrokeColor(cor_borda)
    can.rect(x, y, largura, altura, fill=1, stroke=1)

    # Desenhar o texto centralizado
    can.setFont(fonte, tamanho_fonte)
    can.setFillColor(cor_texto)
    texto_x = x + largura / 2
    texto_y = y + altura / 2 - tamanho_fonte / 2  # Ajustar para centralizar verticalmente
    can.drawCentredString(texto_x, texto_y, texto)

# def Grafico_consumo(meses, consumos):
#     """Gera um gráfico de barras com o histórico de consumo."""
#     drawing = Drawing(280, 150)
#     drawing.add(Rect(0, 0, 280, 170, fillColor=colors.lavender))

#     bc = VerticalBarChart()
#     bc.x = 20
#     bc.y = 20
#     bc.height = 125
#     bc.width = 250
#     bc.data = consumos
#     bc.strokeColor = colors.black
#     bc.barSpacing = 2.5
#     bc.valueAxis.valueMin = 0
#     bc.valueAxis.valueMax = max(max(consumos)) + 5
#     bc.valueAxis.valueStep = 5
#     bc.categoryAxis.categoryNames = meses
#     bc.bars[0].fillColor = colors.aquamarine

#     titulo = String(140, 174, 'Histórico de Consumo', fontSize=10, fontName='Helvetica-Bold', textAnchor='middle')
#     drawing.add(bc)
#     drawing.add(titulo)

#     # Adiciona os valores do eixo y dentro de cada barra
#     for j, tupla in enumerate(consumos):
#         for i, valor in enumerate(tupla):
#             x_texto = bc.x + i * (bc.width / len(tupla)) + (bc.width / len(tupla)) / 2
#             y_texto = bc.y + valor * (bc.height / bc.valueAxis.valueMax) + 5
#             texto = String(x_texto, y_texto, f"{valor}", textAnchor="middle")
#             drawing.add(texto)

#     return drawing