import pygame
import random
import sys
import time

# --------------------------- Configuração ---------------------------
LARGURA_TELA = 820
ALTURA_TELA = 580
COR_FUNDO = (30, 30, 30)
COR_CABECALHO = (40, 40, 40)
COR_BORDA = (200, 200, 200)
COR_TEXTO = (230, 230, 230)
COR_PALAVRA_COMPLETA = (100, 220, 100)
COR_LETRA_FIXA = (220, 220, 220)
COR_LETRA_ATUAL = (255, 200, 60)
COR_LETRA_ERRADA = (220, 100, 100)

MARGEM_ESQUERDA = 18
LARGURA_COLUNA = 120
ESPACAMENTO = 10

GRID_COLS = 5
GRID_ROWS = 6

CELL_PADDING = 4

FPS = 60

# --------------------------- Gerenciador de Palavras ---------------------------
class GerenciadorPalavras:
    def __init__(self, palavras_ativas=None):
        if palavras_ativas is None:
            palavras_ativas = ["apple", "centro", "pedra", "morte", "feixe"]
        palavras_ativas = [p.lower() for p in palavras_ativas if len(p) == 5]
        self.palavras = palavras_ativas[:5]
        self.completadas = {p: False for p in self.palavras}
        
        # Sistema de liberação progressiva
        self.liberadas = {p: set([1]) for p in self.palavras}
        
        # Rastrear progresso de cada palavra
        self.progresso = {p: 0 for p in self.palavras}
        self.letras_colocadas = {p: {} for p in self.palavras}

    def get_letras_permitidas(self):
        """Retorna todas as letras que podem ser sorteadas no momento"""
        letras_permitidas = []
        
        for palavra in self.palavras:
            if self.completadas[palavra]:
                continue
                
            for pos in self.liberadas[palavra]:
                letra = palavra[pos - 1]
                if pos not in self.letras_colocadas[palavra]:
                    letras_permitidas.append((letra, palavra, pos))
        
        return letras_permitidas

    def liberar_posicao_apos_letra(self, letra, palavra_origem, pos_origem):
        """Libera posições baseado no progresso"""
        letra = letra.lower()
        
        # Registra a letra colocada
        self.letras_colocadas[palavra_origem][pos_origem] = letra
        
        # Atualiza o progresso máximo desta palavra
        if pos_origem > self.progresso[palavra_origem]:
            self.progresso[palavra_origem] = pos_origem
        
        # Encontra o progresso MÁXIMO entre todas as palavras
        progresso_maximo_global = max(self.progresso.values())
        
        # PARA CADA PALAVRA: determina quais posições devem estar liberadas
        for palavra in self.palavras:
            if self.completadas[palavra]:
                continue
                
            novas_posicoes_liberadas = set()
            novas_posicoes_liberadas.add(1)
            
            # Libera até progresso_maximo_global + 1
            limite_para_esta_palavra = min(progresso_maximo_global + 1, 5)
            
            for pos in range(2, limite_para_esta_palavra + 1):
                if palavra == palavra_origem or self.progresso[palavra] >= pos - 1:
                    novas_posicoes_liberadas.add(pos)
            
            self.liberadas[palavra] = novas_posicoes_liberadas

    def encontrar_palavra_posicao_para_letra(self, letra, coluna):
        """Encontra qual palavra e posição corresponde a esta letra na coluna dada"""
        letra = letra.lower()
        posicao_alvo = coluna
        
        for palavra in self.palavras:
            if (not self.completadas[palavra] and 
                posicao_alvo in self.liberadas[palavra] and 
                palavra[posicao_alvo - 1] == letra and
                posicao_alvo not in self.letras_colocadas[palavra]):
                return (palavra, posicao_alvo)
        
        return (None, None)

    def verificar_palavra_formada(self, letras_linha):
        """Verifica se a sequência de 5 letras corresponde a alguma palavra ativa"""
        s = ''.join(letras_linha).lower()
        for p in self.palavras:
            if s == p and not self.completadas[p]:
                posicoes_preenchidas = set(self.letras_colocadas[p].keys())
                if posicoes_preenchidas == set(range(1, 6)):
                    return p
        return None

    def marcar_palavra_completa(self, palavra):
        """Marca uma palavra como completa"""
        self.completadas[palavra] = True
        self.liberadas[palavra] = set()

# --------------------------- Gerenciador de Letras ---------------------------
class LetraCaindo:
    def __init__(self, char, palavra_origem, pos_origem, col, row_px, velocidade=120):
        self.char = char
        self.palavra_origem = palavra_origem
        self.pos_origem = pos_origem
        self.col = col
        self.y = row_px
        self.vel = velocidade 
        self.fixa = False

class GerenciadorLetras:
    def __init__(self, x, y, largura, altura, gerenciador_palavras):
        self.x = x
        self.y = y
        self.largura = largura
        self.altura = altura
        self.gp = gerenciador_palavras

        self.cell_w = largura // GRID_COLS
        self.cell_h = altura // GRID_ROWS

        self.grid = [[None for _ in range(GRID_ROWS)] for _ in range(GRID_COLS)]
        self.atual = None
        self.tempo_anterior = pygame.time.get_ticks()
        self.pausado = False
        self.palavra_em_pausa = None
        self.pausa_inicio = None

        self.gerar_nova_letra()

    def gerar_nova_letra(self):
        """Gera uma nova letra baseada nas letras permitidas - SEM RESTRIÇÕES de coluna"""
        letras_permitidas = self.gp.get_letras_permitidas()
        
        if not letras_permitidas:
            # Emergência: procura qualquer posição liberada não preenchida
            for palavra in self.gp.palavras:
                if self.gp.completadas[palavra]:
                    continue
                for pos in self.gp.liberadas[palavra]:
                    if pos not in self.gp.letras_colocadas[palavra]:
                        letra = palavra[pos - 1]
                        letras_permitidas.append((letra, palavra, pos))
                        break
                if letras_permitidas:
                    break
        
        if letras_permitidas:
            letra, palavra_origem, pos_origem = random.choice(letras_permitidas)
            # SEM RESTRIÇÕES - começa em qualquer coluna
            start_x_col = random.randint(0, GRID_COLS - 1)
            self.atual = LetraCaindo(letra, palavra_origem, pos_origem, start_x_col, self.y + 10)

    def mover_letra_esquerda(self):
        """Move para esquerda - SEM RESTRIÇÕES"""
        if not self.atual or self.pausado:
            return
        if self.atual.col > 0:
            self.atual.col -= 1

    def mover_letra_direita(self):
        """Move para direita - SEM RESTRIÇÕES"""
        if not self.atual or self.pausado:
            return
        if self.atual.col < GRID_COLS - 1:
            self.atual.col += 1

    def get_letras_linha_inferior(self):
        """Retorna lista de letras na última linha"""
        linha = []
        r = GRID_ROWS - 1
        for c in range(GRID_COLS):
            val = self.grid[c][r]
            if val is None:
                return []
            linha.append(val)
        return linha

    def pausar_por_palavra(self, palavra):
        self.pausado = True
        self.palavra_em_pausa = palavra
        self.pausa_inicio = pygame.time.get_ticks()

    def update(self, tempo_atual_ms):
        if self.pausado:
            if pygame.time.get_ticks() - self.pausa_inicio >= 2000:
                self.remover_linha_inferior()
                self.pausado = False
                self.palavra_em_pausa = None
                self.pausa_inicio = None
                if not self.atual:
                    self.gerar_nova_letra()
            return

        dt = (tempo_atual_ms - self.tempo_anterior) / 1000.0
        self.tempo_anterior = tempo_atual_ms
        
        if not self.atual:
            self.gerar_nova_letra()
            return

        # Movimento da letra atual - SEM RESTRIÇÕES
        self.atual.y += self.atual.vel * dt

        # Verifica colisão com o fundo
        bottom_y = self.y + self.altura - self.cell_h/2
        if self.atual.y >= bottom_y:
            self.fixar_atual_na_coluna(self.atual.col)
            return

        # Verifica colisão com outras letras
        row = int((self.atual.y - self.y) // self.cell_h)
        if row >= GRID_ROWS - 1:
            self.fixar_atual_na_coluna(self.atual.col)
            return
        if self.grid[self.atual.col][row+1] is not None:
            self.fixar_atual_na_coluna(self.atual.col)
            return

    def fixar_atual_na_coluna(self, col):
        """Fixa a letra atual na coluna especificada - SEM VERIFICAÇÕES"""
        if not self.atual:
            return

        # Encontra a primeira linha livre de baixo pra cima
        for r in range(GRID_ROWS-1, -1, -1):
            if self.grid[col][r] is None:
                self.grid[col][r] = self.atual.char
                
                # Informa ao gerenciador sobre a letra fixada
                coluna_humana = col + 1
                palavra, posicao = self.gp.encontrar_palavra_posicao_para_letra(
                    self.atual.char, coluna_humana
                )
                
                if palavra and posicao:
                    self.gp.liberar_posicao_apos_letra(self.atual.char, palavra, posicao)
                
                break

        self.atual = None

    def remover_linha_inferior(self):
        """Remove a última linha e desloca tudo para baixo"""
        for c in range(GRID_COLS):
            for r in range(GRID_ROWS-1, 0, -1):
                self.grid[c][r] = self.grid[c][r-1]
            self.grid[c][0] = None

    def desenhar(self, tela):
        """Desenha o grid e as letras"""
        font = pygame.font.SysFont("Arial", 28, bold=True)
        
        # Desenha células do grid
        for c in range(GRID_COLS):
            for r in range(GRID_ROWS):
                rect = pygame.Rect(
                    self.x + c * self.cell_w + CELL_PADDING,
                    self.y + r * self.cell_h + CELL_PADDING,
                    self.cell_w - 2*CELL_PADDING,
                    self.cell_h - 2*CELL_PADDING,
                )
                val = self.grid[c][r]
                if val is not None:
                    pygame.draw.rect(tela, (50, 50, 50), rect)
                    texto = font.render(val.upper(), True, COR_LETRA_FIXA)
                    txt_rect = texto.get_rect(center=rect.center)
                    tela.blit(texto, txt_rect)
                else:
                    pygame.draw.rect(tela, (25, 25, 25), rect)

        # Desenha letra atual
        if self.atual:
            c = self.atual.col
            rect = pygame.Rect(
                self.x + c * self.cell_w + CELL_PADDING,
                int(self.atual.y) + CELL_PADDING,
                self.cell_w - 2*CELL_PADDING,
                self.cell_h - 2*CELL_PADDING,
            )
            font2 = pygame.font.SysFont("Arial", 32, bold=True)
            texto = font2.render(self.atual.char.upper(), True, COR_LETRA_ATUAL)
            pygame.draw.rect(tela, (40, 40, 40), rect)
            txt_rect = texto.get_rect(center=rect.center)
            tela.blit(texto, txt_rect)

# --------------------------- Main game ---------------------------
class WordDropGame:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
        pygame.display.set_caption("Word Drop - Movimento Livre")
        self.relogio = pygame.time.Clock()
        self.fonte_titulo = pygame.font.SysFont("Arial", 40, bold=True)
        self.fonte_palavras = pygame.font.SysFont("Arial", 24)
        self.fonte_debug = pygame.font.SysFont("Arial", 14)

        self.gerenciador_palavras = GerenciadorPalavras()

        # Área de jogo
        self.x_area_jogo = 380
        self.y_area_jogo = 30
        self.largura_area_jogo = 430
        self.altura_area_jogo = 540

        self.gerenciador_letras = GerenciadorLetras(
            self.x_area_jogo, self.y_area_jogo,
            self.largura_area_jogo, self.altura_area_jogo,
            self.gerenciador_palavras
        )

    def desenhar_interface(self):
        self.tela.fill(COR_FUNDO)
        
        # Título
        titulo_surf = pygame.Surface((330, 90))
        titulo_surf.fill(COR_CABECALHO)
        pygame.draw.rect(titulo_surf, COR_BORDA, (0, 0, 330, 90), 4)
        texto = self.fonte_titulo.render("WORD DROP", True, COR_TEXTO)
        texto_rect = texto.get_rect(center=(165, 45))
        titulo_surf.blit(texto, texto_rect)
        self.tela.blit(titulo_surf, (18, 15))

        # Lista de palavras com status
        y_pos = 120
        for i, palavra in enumerate(self.gerenciador_palavras.palavras):
            coluna = i % 2
            linha = i // 2
            y_pos_linha = 120 + linha * 70
            
            if self.gerenciador_palavras.completadas[palavra]:
                cor_fundo = COR_PALAVRA_COMPLETA
            else:
                cor_fundo = COR_CABECALHO

            rect_palavra = pygame.Rect(
                MARGEM_ESQUERDA + coluna * (LARGURA_COLUNA + ESPACAMENTO),
                y_pos_linha + 5,
                LARGURA_COLUNA + 5,
                40 + 5
            )
            pygame.draw.rect(self.tela, cor_fundo, rect_palavra)
            pygame.draw.rect(self.tela, COR_BORDA, rect_palavra, 2)
            
            texto = self.fonte_palavras.render(palavra.upper(), True, COR_TEXTO)
            texto_rect = texto.get_rect(center=rect_palavra.center)
            self.tela.blit(texto, texto_rect)

        # Área de jogo
        area_rect = pygame.Rect(self.x_area_jogo, self.y_area_jogo - 8,
                                self.largura_area_jogo + 4, self.altura_area_jogo + 4)
        pygame.draw.rect(self.tela, COR_CABECALHO, area_rect)
        pygame.draw.rect(self.tela, COR_BORDA, area_rect, 3)

        # Grade
        largura_quadrado = self.largura_area_jogo // GRID_COLS
        altura_quadrado = self.altura_area_jogo // GRID_ROWS
        for coluna in range(GRID_COLS):
            for linha in range(GRID_ROWS):
                quadrado_rect = pygame.Rect(
                    self.x_area_jogo + coluna * largura_quadrado + 3,
                    self.y_area_jogo + linha * altura_quadrado - 6,
                    largura_quadrado, altura_quadrado
                )
                pygame.draw.rect(self.tela, COR_BORDA, quadrado_rect, 1)

        # Desenha letras
        self.gerenciador_letras.desenhar(self.tela)

        # Mensagem de pausa
        if self.gerenciador_letras.pausado and self.gerenciador_letras.palavra_em_pausa:
            fonte = pygame.font.SysFont("Arial", 30, bold=True)
            mensagem = f"PALAVRA FORMADA: {self.gerenciador_letras.palavra_em_pausa.upper()}"
            textsurf = fonte.render(mensagem, True, COR_PALAVRA_COMPLETA)
            rect = textsurf.get_rect(center=(LARGURA_TELA // 2, 50))
            self.tela.blit(textsurf, rect)

    def verificar_palavras_formadas(self):
        letras_linha_inferior = self.gerenciador_letras.get_letras_linha_inferior()
        if len(letras_linha_inferior) == GRID_COLS:
            palavra_formada = self.gerenciador_palavras.verificar_palavra_formada(letras_linha_inferior)
            if palavra_formada:
                self.gerenciador_palavras.marcar_palavra_completa(palavra_formada)
                self.gerenciador_letras.pausar_por_palavra(palavra_formada)
                return True
        return False

    def run(self):
        running = True
        while running:
            tempo_atual = pygame.time.get_ticks()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_LEFT and not self.gerenciador_letras.pausado:
                        self.gerenciador_letras.mover_letra_esquerda()
                    elif event.key == pygame.K_RIGHT and not self.gerenciador_letras.pausado:
                        self.gerenciador_letras.mover_letra_direita()
                    elif event.key == pygame.K_r:
                        novas_palavras = ["apple", "centro", "pedra", "morte", "feixe"]
                        random.shuffle(novas_palavras)
                        self.gerenciador_palavras = GerenciadorPalavras(novas_palavras)
                        self.gerenciador_letras.gp = self.gerenciador_palavras

            # Atualiza letras
            self.gerenciador_letras.update(tempo_atual)

            # Verifica formação de palavras
            if not self.gerenciador_letras.pausado:
                self.verificar_palavras_formadas()

            # Desenha interface
            self.desenhar_interface()
            pygame.display.flip()
            self.relogio.tick(FPS)

        pygame.quit()
        sys.exit()

if __name__ == '__main__':
    game = WordDropGame()
    game.run()