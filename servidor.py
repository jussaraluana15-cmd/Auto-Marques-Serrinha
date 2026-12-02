import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent
BANCO = BASE / 'banco.db'


def iniciar_banco():
    with closing(sqlite3.connect(BANCO)) as con, con:
        con.executescript((BASE / 'schema.sql').read_text(encoding='utf-8'))


def validar_agendamento(entrada):
    limites = {
        'nome_cliente': 100, 'telefone': 20, 'email': 100, 'veiculo': 100,
        'placa': 7, 'servico': 100, 'data_agendamento': 10, 'horario': 5,
        'observacoes': 65535,
    }
    dados = {}
    for campo, limite in limites.items():
        valor = entrada.get(campo, '')
        if not isinstance(valor, str):
            raise ValueError(f'O campo {campo} deve ser um texto.')
        valor = valor.strip()
        if not valor and campo not in ('email', 'observacoes'):
            raise ValueError(f'Preencha o campo {campo}.')
        bytes_valor = valor.encode('utf-8')
        tamanho = len(bytes_valor) if campo == 'observacoes' else len(valor)
        if tamanho > limite:
            raise ValueError(f'O campo {campo} excede o tamanho permitido.')
        dados[campo] = valor
    dados['placa'] = dados['placa'].upper()
    if not re.fullmatch(r'[A-Z0-9]{7}', dados['placa']):
        raise ValueError('A placa deve conter 7 letras ou números.')
    if dados['email'] and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', dados['email']):
        raise ValueError('Informe um e-mail válido.')
    servicos = (
        'Mecânica / Revisão', 'Borracharia', 'Lava Rápido',
        'Troca de Óleo e Filtro', 'Guincho 24h',
        'Serviços de Solda', 'Recarga de Bateria',
    )
    if dados['servico'] not in servicos:
        raise ValueError('Selecione um serviço disponível no formulário.')
    try:
        data = date.fromisoformat(dados['data_agendamento'])
        if data.isoformat() != dados['data_agendamento']:
            raise ValueError
    except ValueError:
        raise ValueError('Informe uma data válida.') from None
    if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', dados['horario']):
        raise ValueError('Informe um horário válido.')
    return dados


class Servidor(BaseHTTPRequestHandler):
    def responder(self, status, dados, tipo='application/json; charset=utf-8'):
        corpo = json.dumps(dados, ensure_ascii=False).encode('utf-8') if isinstance(dados, dict) else dados
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        rota = urlsplit(self.path).path
        arquivos = {
            '/': ('index.html', 'text/html'),
            '/index.html': ('index.html', 'text/html'),
            '/lista.html': ('lista.html', 'text/html'),
            '/style.css': ('style.css', 'text/css'),
            '/script.js': ('script.js', 'text/javascript'),
            '/logo.png': ('logo.png', 'image/png'),
            '/oficina.png': ('oficina.png', 'image/png'),
        }
        if rota in arquivos:
            nome, tipo = arquivos[rota]
            return self.responder(200, (BASE / nome).read_bytes(), tipo if tipo.startswith('image/') else tipo + '; charset=utf-8')
        if rota != '/api/agendamentos':
            return self.responder(404, {'erro': 'Página não encontrada.'})
        try:
            with closing(sqlite3.connect(BANCO)) as con, con:
                con.row_factory = sqlite3.Row
                registros = con.execute('SELECT * FROM Agendamentos ORDER BY id_agendamento').fetchall()
            self.responder(200, {'agendamentos': [dict(item) for item in registros]})
        except sqlite3.Error:
            self.responder(503, {'erro': 'Não foi possível acessar o banco de dados. Tente novamente ou avise o responsável pelo sistema.'})

    def do_POST(self):
        if urlsplit(self.path).path != '/api/agendamentos':
            return self.responder(404, {'erro': 'Rota não encontrada.'})
        if self.headers.get_content_type() != 'application/json':
            return self.responder(415, {'erro': 'Envie os dados no formato JSON.'})
        try:
            tamanho = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.responder(400, {'erro': 'Tamanho inválido.'})
        if tamanho > 131072:
            return self.responder(413, {'erro': 'Os dados enviados excedem o tamanho permitido.'})
        if tamanho <= 0:
            return self.responder(400, {'erro': 'Envie os dados do agendamento.'})
        try:
            entrada = json.loads(self.rfile.read(tamanho))
        except (ValueError, UnicodeError, RecursionError):
            return self.responder(400, {'erro': 'O JSON enviado é inválido.'})
        if not isinstance(entrada, dict):
            return self.responder(400, {'erro': 'Envie um objeto JSON com os dados do agendamento.'})
        try:
            dados = validar_agendamento(entrada)
        except UnicodeError:
            return self.responder(422, {'erro': 'Revise os caracteres dos campos.'})
        except ValueError as erro:
            return self.responder(422, {'erro': str(erro)})
        try:
            with closing(sqlite3.connect(BANCO)) as con, con:
                cursor = con.execute('''INSERT INTO Agendamentos
                    (nome_cliente, telefone, email, veiculo, placa, servico,
                     data_agendamento, horario, observacoes)
                    VALUES (:nome_cliente, :telefone, :email, :veiculo, :placa,
                            :servico, :data_agendamento, :horario, :observacoes)''', dados)
                identificador = cursor.lastrowid
            self.responder(201, {'mensagem': 'Agendamento realizado com sucesso!', 'id_agendamento': identificador})
        except sqlite3.Error:
            self.responder(503, {'erro': 'Não foi possível acessar o banco de dados. Tente novamente ou avise o responsável pelo sistema.'})

    def metodo_nao_permitido(self):
        self.responder(405, {'erro': 'Método não permitido.'})

    do_DELETE = do_PUT = do_PATCH = do_OPTIONS = metodo_nao_permitido


if __name__ == '__main__':
    iniciar_banco()
    print('Auto Marques Serrinha: http://127.0.0.1:8000', flush=True)
    try:
        ThreadingHTTPServer(('127.0.0.1', 8000), Servidor).serve_forever()
    except KeyboardInterrupt:
        print('\nServidor encerrado.')
