from flask import Blueprint, redirect, render_template, request, send_file, send_from_directory, flash, session
import psycopg2
import io


bp = Blueprint('usuario', __name__)


def ligar_banco():
    return psycopg2.connect(
        host="localhost",
        dbname="StackData",
        user="postgres",
        password="senai"
    )


@bp.route('/registrar', methods=['GET', 'POST'])
def registrar():
    if request.method == 'POST':
        nome = request.form['nome']
        cpf = request.form['cpf']
        email = request.form['email']
        telefone = request.form['telefone']
        datanas = request.form['datanas']
        genero = request.form['genero']
        senha = request.form['senha']
        rep_senha = request.form['rep_senha']
        if rep_senha != senha:
            flash('As senhas digitadas não coincidem!')
            return redirect('/registrar')
        banco = ligar_banco()
        cursor = banco.cursor()
        cursor.execute("""
                SELECT nome_usuario, cpf_usuario, email_usuario, telefone_usuario 
                FROM usuarios WHERE cpf_usuario = %s OR email_usuario = %s OR nome_usuario = %s OR telefone_usuario = %s
            """, (cpf, email, nome, telefone))
        existente = cursor.fetchone()
        if existente:
            if existente[0] == nome:
                flash('Este nome de usuário já está em uso!')
            elif existente[1] == cpf:
                flash('Este CPF já está cadastrado!')
            elif existente[2] == email:
                flash('Este email já está cadastrado!')
            else:
                flash('Este telefone já está cadastrado!')
            cursor.close()
            banco.close()
            return redirect('/registrar')
        cursor.execute("""
                INSERT INTO usuarios (
                    nome_usuario, cpf_usuario, email_usuario, telefone_usuario,
                    data_nascimento, genero_usuario, senha_usuario
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (nome, cpf, email, telefone, datanas, genero, senha))
        banco.commit()
        cursor.close()
        banco.close()
        return redirect('/login')
    return render_template('registrar.html')


@bp.get('/perfil')
def perfil():
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    id_usuario = session['Usuario_Logado']
    cursor.execute("SELECT * FROM usuarios WHERE id_usuario = %s;", (id_usuario,))
    usuario = cursor.fetchone()
    cursor.execute("""
            SELECT id_projeto, titulo_projeto, status_projeto, descricao_projeto, tecnologias_projeto,
                   colaboradores_projeto, links_externos FROM projetos WHERE id_usuario = %s ORDER BY id_projeto DESC
        """, (id_usuario,))
    projetos = cursor.fetchall()
    banco.close()
    return render_template('perfil.html', usuario=usuario, projetos=projetos)


def recuperar_foto_usuario(id_usuario):
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute("SELECT foto_perfil FROM usuarios WHERE id_usuario = %s;", (id_usuario,))
    imagem = cursor.fetchone()
    banco.close()
    return imagem[0] if imagem else None


@bp.route('/imagem_usuario/<int:id_usuario>')
def imagem_usuario(id_usuario):
    foto = recuperar_foto_usuario(id_usuario)
    if foto:
        return send_file(
            io.BytesIO(foto),
            mimetype='image/png',
            download_name=f'usuario_{id_usuario}.png'
        )
    else:
        return send_from_directory('static/img', 'perfil-cabecalho.svg')


@bp.route('/editar_usuario/<int:id_usuario>', methods=['GET', 'POST'])
def editar_usuario(id_usuario):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    if request.method == 'POST':
        nome = request.form['nome']
        biografia = request.form['biografia']
        telefone = request.form['telefone']
        genero = request.form['genero']

        email = request.form['email']
        linkedin = request.form['linkedin']
        instagram = request.form['instagram']
        github = request.form['github']
        whatsapp= request.form['whatsapp']

        tag1 = request.form['tag1']
        tag2 = request.form['tag2']
        tag3 = request.form['tag3']
        tag4 = request.form['tag4']

        formacao1 = request.form['formacao1']
        formacao2 = request.form['formacao2']
        formacao3 = request.form['formacao3']
        formacao4 = request.form['formacao4']

        foto = request.files.get("foto")
        foto_blob = foto.read() if foto and foto.filename else None

        if foto_blob:
            cursor.execute("""
                UPDATE usuarios
                SET nome_usuario=%s, biografia_usuario=%s, telefone_usuario=%s, genero_usuario=%s, email_usuario=%s,
                    linkedin_link=%s, instagram_link=%s, github_link=%s, whatsapp_link=%s,
                    tag1=%s, tag2=%s, tag3=%s, tag4=%s,
                    formacao1=%s, formacao2=%s, formacao3=%s, formacao4=%s, foto_perfil=%s WHERE id_usuario=%s""",
                     (nome, biografia, telefone, genero, email, linkedin, instagram, github, whatsapp,
                    tag1, tag2, tag3, tag4, formacao1, formacao2, formacao3, formacao4, foto_blob, id_usuario))
        else:
             cursor.execute("""
                UPDATE usuarios
                SET nome_usuario=%s, biografia_usuario=%s, telefone_usuario=%s, genero_usuario=%s, email_usuario=%s,
                    linkedin_link=%s, instagram_link=%s, github_link=%s, whatsapp_link=%s,
                    tag1=%s, tag2=%s, tag3=%s, tag4=%s,
                    formacao1=%s, formacao2=%s, formacao3=%s, formacao4=%s WHERE id_usuario=%s""",
                     (nome, biografia, telefone, genero, email, linkedin, instagram, github, whatsapp,
                    tag1, tag2, tag3, tag4, formacao1, formacao2, formacao3, formacao4, id_usuario))
        banco.commit()
        banco.close()
        flash("Informações atualizadas com sucesso!")
        return redirect('/perfil')
    cursor.execute("SELECT * FROM usuarios WHERE id_usuario = %s;", (id_usuario,))
    usuario = cursor.fetchone()
    banco.close()
    return render_template("editar_inf_pessoal.html", usuario=usuario)


@bp.get('/busca_perfil/<int:pagina>')
def busca_perfil(pagina):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    busca = request.args.get("busca", "").strip()
    ordem = request.args.get("ordenar", "")
    itens_por_pagina = 9
    offset = (pagina - 1) * itens_por_pagina
    banco = ligar_banco()
    cursor = banco.cursor()
    sql = """
        SELECT id_usuario, nome_usuario, foto_perfil, tag1, tag2, tag3, tag4
        FROM usuarios
        WHERE 1=1
    """
    params = []
    if busca:
        termo = f"%{busca}%"
        sql += """
            AND (
                nome_usuario ILIKE %s
                OR tag1 ILIKE %s OR tag2 ILIKE %s
                OR tag3 ILIKE %s OR tag4 ILIKE %s
            )
        """
        params.extend([termo] * 5)
    if ordem == "crescente":
        sql += " ORDER BY nome_usuario ASC"
    elif ordem == "decrescente":
        sql += " ORDER BY nome_usuario DESC"
    else:
        sql += " ORDER BY id_usuario DESC"
    sql += " LIMIT %s OFFSET %s"
    params.extend([itens_por_pagina, offset])
    cursor.execute(sql, params)
    usuarios = cursor.fetchall()
    count_sql = "SELECT COUNT(*) FROM usuarios WHERE 1=1"
    count_params = []
    if busca:
        count_sql += """
            AND (
                nome_usuario ILIKE %s
                OR tag1 ILIKE %s OR tag2 ILIKE %s
                OR tag3 ILIKE %s OR tag4 ILIKE %s
            )
        """
        count_params.extend([termo] * 5)
    cursor.execute(count_sql, count_params)
    total = cursor.fetchone()[0]
    total_paginas = (total + itens_por_pagina - 1) // itens_por_pagina
    banco.close()

    return render_template(
        "busca_perfil.html",
        perfis=usuarios,
        pagina=pagina,
        total_paginas=total_paginas,
        busca=busca,
        ordem=ordem,
        total_resultados=total,
        titulo=f"Resultado da busca por '{busca}':" if busca else "Todos os perfis",
        subtitulo=f"encontrou {total} resultado(s)" if busca else "Navegue por todos os usuários"
    )


@bp.get('/perfil_publico/<int:id_usuario>')
def perfil_publico(id_usuario):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE id_usuario = %s", (id_usuario,))
    usuario = cursor.fetchone()
    if not usuario:
        banco.close()
        return "Usuário não encontrado", 404
    cursor.execute("""
        SELECT 
            id_projeto, titulo_projeto, status_projeto, descricao_projeto, tecnologias_projeto,
            colaboradores_projeto, links_externos FROM projetos WHERE id_usuario = %s ORDER BY id_projeto DESC
        """, (id_usuario,))
    projetos = cursor.fetchall()
    banco.close()
    return render_template(
        "perfil_publico.html",
        usuario=usuario,
        projetos=projetos
    )


@bp.route('/excluir_conta')
def excluir_conta():
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    id_usuario = session['Usuario_Logado']
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute("DELETE FROM projetos WHERE id_usuario = %s;", (id_usuario,))
    cursor.execute("DELETE FROM usuarios WHERE id_usuario = %s;", (id_usuario,))
    banco.commit()
    banco.close()
    session.clear()
    flash("Sua conta foi excluída com sucesso.", "success")
    return redirect('/login')