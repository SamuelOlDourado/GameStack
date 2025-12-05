from flask import Flask, render_template, redirect,request, session, flash
from rotas import usuario, projetos
import psycopg2


app = Flask(__name__)
app.secret_key='gamerRaiz'


def ligar_banco():
    return psycopg2.connect(
        host="localhost",
        dbname="StackData",
        user="postgres",
        password="senai"
    )


@app.context_processor
def inject_user():
    return dict(id_usuario=session.get('Usuario_Logado'))


app.register_blueprint(usuario.bp)
app.register_blueprint(projetos.bp)


@app.get('/')
def home():
    return render_template('index.html')


@app.route('/contato', methods=['GET', 'POST'])
def contato():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        assunto = request.form['assunto']
        mensagem = request.form['mensagem']
        id_usuario = session.get('Usuario_Logado')
        banco = ligar_banco()
        cursor = banco.cursor()
        cursor.execute("""
            INSERT INTO contato (id_usuario, nome_contato, email_contato, assunto_contato, mensagem_contato)
            VALUES (%s, %s, %s, %s, %s)
        """, (id_usuario, nome, email, assunto, mensagem))
        banco.commit()
        banco.close()
        return redirect('/contato')
    return render_template('contato.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        cpf = request.form['cpf']
        banco = ligar_banco()
        cursor = banco.cursor()
        cursor.execute("""
            SELECT id_usuario, email_usuario, senha_usuario, cpf_usuario
            FROM usuarios WHERE cpf_usuario = %s;
        """, (cpf,))
        usuario = cursor.fetchone()
        banco.close()
        if usuario:
            id_usuario, email_banco, senha_banco, cpf_banco = usuario
            if email == email_banco and senha == senha_banco:
                session['Usuario_Logado'] = id_usuario
                return redirect('/')
        flash("Usuário, senha ou CPF incorretos.", "danger")
        return redirect('/login')
    return render_template('login.html')


@app.route('/deslogar')
def deslogar():
    session.clear()
    return redirect('/login')


if __name__ == '__main__':
    app.run()