-- SQLite: estrutura do banco local, criada automaticamente pelo servidor.py.
CREATE TABLE IF NOT EXISTS Agendamentos (
    id_agendamento INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_cliente VARCHAR(100) NOT NULL,
    telefone VARCHAR(20) NOT NULL,
    email VARCHAR(100),
    veiculo VARCHAR(100) NOT NULL,
    placa CHAR(7) NOT NULL,
    servico VARCHAR(100) NOT NULL,
    data_agendamento DATE NOT NULL,
    horario TIME NOT NULL,
    observacoes TEXT
);
