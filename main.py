import os
import json
import time
from datetime import datetime

from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from selenium.webdriver.support.events import AbstractEventListener, EventFiringWebDriver


# ==========================
# CONFIGURAÇÕES
# ==========================
URL_SIGAA = "https://sigaa.ifal.edu.br/sigaa/public"
PASTA_OUTPUT = "output"


# ==========================
# EVENT LISTENER (DESAFIO 3)
# ==========================
class Escuta(AbstractEventListener):
    def before_navigate_to(self, url, driver):
        print(f"➡️ Indo para: {url}")

    def after_navigate_to(self, url, driver):
        print(f"✅ Página carregada: {url}")

    def before_navigate_back(self, driver):
        print("⬅️ Voltando para a página anterior...")

    def after_navigate_back(self, driver):
        print(f"⬅️ Voltou para a página anterior. URL atual: {driver.current_url}")


# ==========================
# FUNÇÕES AUXILIARES
# ==========================
def garantir_pasta_output():
    if not os.path.exists(PASTA_OUTPUT):
        os.makedirs(PASTA_OUTPUT)


def salvar_arquivo(caminho, conteudo, modo="w", encoding="utf-8"):
    with open(caminho, modo, encoding=encoding) as f:
        f.write(conteudo)


def logar_execucao(texto):
    caminho_log = os.path.join(PASTA_OUTPUT, "logs_execucao.txt")
    salvar_arquivo(caminho_log, texto + "\n", modo="a")


def extrair_texto_apresentacao(html):
    soup = BeautifulSoup(html, "html.parser")

    conteudo = soup.find(id="conteudo")
    if not conteudo:
        return []

    linhas = []
    for linha in conteudo.get_text("\n").split("\n"):
        linha = linha.strip()
        if linha:
            linhas.append(linha)

    return linhas


def copiar_com_ctrl_a_ctrl_c(driver, elemento):
    actions = ActionChains(driver)
    elemento.click()
    actions.key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL).perform()
    time.sleep(0.3)
    actions.key_down(Keys.CONTROL).send_keys("c").key_up(Keys.CONTROL).perform()


# ==========================
# MAIN
# ==========================
def main():
    print("🚀 Iniciando automação...")

    garantir_pasta_output()

    # --- Driver Firefox ---
    driver_original = webdriver.Firefox()
    driver_original.set_window_size(1100, 900)

    # --- Liga o EventFiringWebDriver com a Escuta ---
    driver = EventFiringWebDriver(driver_original, Escuta())

    wait = WebDriverWait(driver, 15)

    try:
        # 1) Abrir o SIGAA
        driver.get(URL_SIGAA)

        # 2) Clicar em "Técnico"
        tecnico = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//span[contains(.,'Técnico')]"))
        )
        tecnico.click()

        # 3) Abrir "Consulte os cursos técnicos oferecidos pelo IFAL."
        cursos = wait.until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Consulte os cursos técnicos oferecidos pelo IFAL."))
        )
        cursos.click()

        # 4) Selecionar Campus Maceió
        dropdown = wait.until(
            EC.presence_of_element_located((By.NAME, "form:j_id_jsp_873521998_7"))
        )
        dropdown.click()

        opcao_maceio = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//option[contains(.,'CAMPUS MACEIO')]"))
        )
        opcao_maceio.click()

        # 5) Clicar em consultar
        consultar = wait.until(
            EC.element_to_be_clickable((By.ID, "form:consultarCursos"))
        )
        consultar.click()

        # 6) Abrir o curso (linha 7) e depois clicar no ícone de detalhes
        curso_linha = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".linhaImpar:nth-child(7) > td:nth-child(1)"))
        )
        curso_linha.click()

        detalhes = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".linhaImpar:nth-child(7) img"))
        )
        detalhes.click()

        # 7) Tentar abrir "Alunos Ativos"
        print("🔎 Tentando abrir: Alunos Ativos...")

        try:
            alunos_ativos = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(.,'Alunos Ativos')]"))
            )
            alunos_ativos.click()

            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "tbody")))
            html = driver.page_source

            # salva html
            caminho_html = os.path.join(PASTA_OUTPUT, "alunos_ativos.html")
            salvar_arquivo(caminho_html, html)

            # salva json (tabela)
            soup = BeautifulSoup(html, "html.parser")
            tabela = soup.find("tbody")

            linhas = []
            if tabela:
                for tr in tabela.find_all("tr"):
                    cols = [td.get_text(strip=True) for td in tr.find_all("td")]
                    if cols:
                        linhas.append(cols)

            dados = {
                "tipo": "alunos_ativos",
                "data_execucao": datetime.now().isoformat(),
                "linhas_extraidas": linhas
            }

            caminho_json = os.path.join(PASTA_OUTPUT, "alunos_ativos.json")
            salvar_arquivo(caminho_json, json.dumps(dados, ensure_ascii=False, indent=4))

            print(f"✅ Alunos Ativos extraído com sucesso! ({len(linhas)} linhas)")
            logar_execucao("✅ Extração feita: Alunos Ativos")

        except:
            # Plano B: Extrair "Apresentação"
            print("⚠️ Não encontrei 'Alunos Ativos'.")
            print("➡️ Vou extrair a aba 'Apresentação' do curso (conteúdo informativo).")

            wait.until(EC.visibility_of_element_located((By.ID, "conteudo")))
            html = driver.page_source

            caminho_html = os.path.join(PASTA_OUTPUT, "apresentacao_curso.html")
            salvar_arquivo(caminho_html, html)

            linhas = extrair_texto_apresentacao(html)

            dados = {
                "tipo": "apresentacao_curso",
                "data_execucao": datetime.now().isoformat(),
                "linhas_extraidas": linhas
            }

            caminho_json = os.path.join(PASTA_OUTPUT, "apresentacao_curso.json")
            salvar_arquivo(caminho_json, json.dumps(dados, ensure_ascii=False, indent=4))

            print(f"📌 Linhas extraídas: {len(linhas)}")
            logar_execucao("⚠️ Alunos Ativos não encontrado. Extração feita: Apresentação do Curso")

        # 8) Demonstração do desafio: voltar página
        driver.back()
        time.sleep(2)

        print("🎉 Finalizado com sucesso!")

    except Exception as e:
        print("❌ Erro durante a automação!")
        print(e)
        logar_execucao(f"❌ ERRO: {str(e)}")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()