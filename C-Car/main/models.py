from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

# Estas classes espelham o schema.sql, que é quem cria as tabelas.
# Os relationship não criam colunas: são atalhos para ir de um objeto a outro.
db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def ativar_chaves_estrangeiras(conexao, _registro):
    """O SQLite só confere as chaves estrangeiras se isto rodar a cada conexão."""
    cursor = conexao.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.close()


# ================= ESTOQUE =================

class StatusCarro(db.Model):
    __tablename__ = "Status_Carro"

    id = db.Column(db.Integer, primary_key = True)
    nome = db.Column(db.String(30), nullable= False, unique= True)

    carros = db.relationship("Carro", back_populates="status")


class Carro(db.Model):
    __tablename__ = "Carro"

    chassi = db.Column(db.String(17), primary_key=True)
    marca = db.Column(db.String(50), nullable=False)
    modelo = db.Column(db.String(100), nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    km = db.Column(db.Integer, nullable=False, default=0)
    cor = db.Column(db.String(30))
    qtd_de_donos = db.Column(db.Integer, nullable=False, default=0)
    preco = db.Column(db.Numeric(12, 2), nullable=False)
    id_status = db.Column(db.Integer, db.ForeignKey("Status_Carro.id"), nullable=False)
    # Usadas pelo site para montar o card e a página do carro
    categoria = db.Column(db.String(30), nullable=False)
    imagem = db.Column(db.String(200), nullable=False)  # caminho da foto dentro de static/
    texto_alternativo = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(100), nullable=False, unique=True)  # nome do carro na URL

    status = db.relationship("StatusCarro", back_populates="carros")
    # uselist=False: um carro tem no máximo uma venda, não uma lista
    venda = db.relationship("Venda", back_populates="carro", uselist=False)


# ================= PESSOAS =================

class Cliente(db.Model):
    __tablename__ = "Cliente"

    cpf = db.Column(db.String(11), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    email = db.Column(db.String(100), unique=True)

    # cascade: apagar o cliente apaga também os telefones dele
    telefones = db.relationship("TelefoneCliente", back_populates="cliente", cascade="all, delete-orphan")
    compras = db.relationship("Venda", back_populates="cliente")


class TelefoneCliente(db.Model):
    __tablename__ = "Telefone_Cliente"

    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(15), nullable=False)
    cpf_cliente = db.Column(db.String(11), db.ForeignKey("Cliente.cpf", ondelete="CASCADE"), nullable=False)

    cliente = db.relationship("Cliente", back_populates="telefones")


class Cargo(db.Model):
    __tablename__ = "Cargo"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(30), nullable=False, unique=True)

    funcionarios = db.relationship("Funcionario", back_populates="cargo")


class Funcionario(db.Model):
    __tablename__ = "Funcionario"

    cpf = db.Column(db.String(11), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    email = db.Column(db.String(100), unique=True)
    data_admissao = db.Column(db.Date, nullable=False)
    salario = db.Column(db.Numeric(10, 2), nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("Cargo.id"), nullable=False)
    cpf_chefe = db.Column(db.String(11), db.ForeignKey("Funcionario.cpf"))  # vazio para o próprio chefe

    cargo = db.relationship("Cargo", back_populates="funcionarios")
    # A tabela aponta para ela mesma; remote_side marca qual lado é o chefe
    chefe = db.relationship("Funcionario", back_populates="subordinados", remote_side=[cpf])
    subordinados = db.relationship("Funcionario", back_populates="chefe")
    telefones = db.relationship("TelefoneFuncionario", back_populates="funcionario", cascade="all, delete-orphan")
    vendedor = db.relationship("Vendedor", back_populates="funcionario", uselist=False)


class TelefoneFuncionario(db.Model):
    __tablename__ = "Telefone_Funcionario"

    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(15), nullable=False)
    cpf_funcionario = db.Column(db.String(11), db.ForeignKey("Funcionario.cpf", ondelete="CASCADE"), nullable=False)

    funcionario = db.relationship("Funcionario", back_populates="telefones")


class Vendedor(db.Model):
    __tablename__ = "Vendedor"

    # Chave primária e estrangeira ao mesmo tempo: todo vendedor é um funcionário
    cpf = db.Column(db.String(11), db.ForeignKey("Funcionario.cpf"), primary_key=True)
    percentual_comissao = db.Column(db.Numeric(5, 2), nullable=False, default=2)

    funcionario = db.relationship("Funcionario", back_populates="vendedor")
    vendas = db.relationship("Venda", back_populates="vendedor")


# ================= VENDAS =================

class FormaPagamento(db.Model):
    __tablename__ = "Forma_Pagamento"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(30), nullable=False, unique=True)

    vendas = db.relationship("Venda", back_populates="forma_pagamento")


class Venda(db.Model):
    __tablename__ = "Venda"

    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Date, nullable=False)
    valor = db.Column(db.Numeric(12, 2), nullable=False)
    percentual_comissao = db.Column(db.Numeric(5, 2), nullable=False)  # percentual no dia da venda
    id_forma_pagamento = db.Column(db.Integer, db.ForeignKey("Forma_Pagamento.id"), nullable=False)
    cpf_cliente = db.Column(db.String(11), db.ForeignKey("Cliente.cpf"), nullable=False)
    cpf_vendedor = db.Column(db.String(11), db.ForeignKey("Vendedor.cpf"), nullable=False)
    chassi_carro = db.Column(db.String(17), db.ForeignKey("Carro.chassi"), nullable=False, unique=True)  # cada carro é vendido uma vez

    forma_pagamento = db.relationship("FormaPagamento", back_populates="vendas")
    cliente = db.relationship("Cliente", back_populates="compras")
    vendedor = db.relationship("Vendedor", back_populates="vendas")
    carro = db.relationship("Carro", back_populates="venda")
