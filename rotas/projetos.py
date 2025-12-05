from flask import Blueprint, redirect, render_template, request, send_file, send_from_directory, session, flash, url_for
import psycopg2
import io


bp = Blueprint('projetos', __name__)


def ligar_banco():
    return psycopg2.connect(
        host="localhost",
        dbname="StackData",
        user="postgres",
        password="senai"
    )


@bp.route('/adicionar_projeto', methods=['GET', 'POST'])
def adicionar_projeto():
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    id_usuario = session['Usuario_Logado']
    banco = ligar_banco()
    cursor = banco.cursor()
    if request.method == 'POST':
        titulo = request.form['nome']
        status = request.form['status']
        descricao = request.form['descricao']
        tecnologias = request.form['tecnologias']
        colaboradores = request.form['colaboradores']
        links = request.form['links']
        genero = request.form['genero']

        capa = request.files.get('capa')
        img1 = request.files.get('img1')
        img2 = request.files.get('img2')
        img3 = request.files.get('img3')

        limites = {
            "Título": (titulo, 100),
            "Status": (status, 50),
            "Descrição": (descricao, 300),
            "Tecnologias": (tecnologias, 250),
            "Colaboradores": (colaboradores, 250),
            "Gênero": (genero, 50)
        }

        for nome_campo, (valor, limite) in limites.items():
            if len(valor) > limite:
                flash(f"O campo {nome_campo} excede {limite} caracteres!", "erro")
                banco.close()
                return redirect('/adicionar_projeto')

        cursor.execute("""
             SELECT id_projeto FROM projetos
             WHERE titulo_projeto = %s
         """, (titulo,))

        projeto_existe = cursor.fetchone()

        if projeto_existe:
            flash('Já existe um projeto cadastrado com esse nome!', 'erro')
            cursor.close()
            banco.close()
            return redirect('/criar_projeto')

        if not capa or not img1 or not img2 or not img3:
            flash("Envie a capa e as 3 imagens do projeto!")
            banco.close()
            return redirect('/adicionar_projeto')

        capa_blob = capa.read()
        img1_blob = img1.read()
        img2_blob = img2.read()
        img3_blob = img3.read()

        cursor.execute("""
            INSERT INTO projetos (id_usuario, titulo_projeto, status_projeto, descricao_projeto, genero_projeto,
                tecnologias_projeto, colaboradores_projeto, links_externos, capa_projeto, img1, img2, img3
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (id_usuario, titulo, status, descricao, genero, tecnologias, colaboradores, links, capa_blob, img1_blob, img2_blob, img3_blob))
        banco.commit()
        banco.close()
        flash("Projeto adicionado com sucesso!")
        return redirect(url_for('usuario.perfil'))
    banco.close()
    return render_template('adicionar_projeto.html')


@bp.route('/imagem_projeto/<int:id_projeto>/<int:numero>')
def imagem_projeto(id_projeto, numero):
    colunas = ["capa_projeto", "img1", "img2", "img3"]
    if numero < 0 or numero > 3:
        return send_from_directory("static/img/perfil", "projeto-generico.svg")
    coluna = colunas[numero]
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute(f"SELECT {coluna} FROM projetos WHERE id_projeto = %s;", (id_projeto,))
    imagem = cursor.fetchone()
    banco.close()
    if imagem and imagem[0]:
        return send_file(io.BytesIO(imagem[0]), mimetype='image/png')
    return send_from_directory("static/img/perfil", "projeto-generico.svg")


@bp.route('/excluir_projeto/<int:id_projeto>')
def excluir_projeto(id_projeto):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    id_usuario = session['Usuario_Logado']
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute(
        "DELETE FROM projetos WHERE id_projeto = %s AND id_usuario = %s;",
        (id_projeto, id_usuario)
    )
    banco.commit()
    banco.close()
    flash("Projeto excluído com sucesso!")
    return redirect('/perfil')


@bp.route('/editar_projeto/<int:id_projeto>', methods=['GET', 'POST'])
def editar_projeto(id_projeto):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    if request.method == 'GET':
        cursor.execute("""
            SELECT id_projeto, titulo_projeto, status_projeto, descricao_projeto, genero_projeto,
                   tecnologias_projeto, colaboradores_projeto, links_externos, capa_projeto, img1, img2, img3
            FROM projetos WHERE id_projeto = %s;
        """, (id_projeto,))
        projeto = cursor.fetchone()
        banco.close()
        return render_template('editar_projeto.html', projeto=projeto)

    titulo = request.form['Nome']
    status = request.form['status']
    descricao = request.form['Descricao']
    genero = request.form['Genero']
    tecnologias = request.form['tecnologias']
    colaboradores = request.form['colaboradores']
    links = request.form['links']

    capa = request.files.get("capa")
    img1 = request.files.get("img1")
    img2 = request.files.get("img2")
    img3 = request.files.get("img3")

    limites = {
        "Título": (titulo, 100),
        "Status": (status, 50),
        "Descrição": (descricao, 300),
        "Tecnologias": (tecnologias, 250),
        "Colaboradores": (colaboradores, 250),
        "Gênero": (genero, 50)
    }

    for nome_campo, (valor, limite) in limites.items():
        if len(valor) > limite:
            flash(f"O campo {nome_campo} excede {limite} caracteres!", "erro")
            banco.close()
            return redirect(f"/editar_projeto/{id_projeto}")

    capa_blob = capa.read() if capa and capa.filename else None
    img1_blob = img1.read() if img1 and img1.filename else None
    img2_blob = img2.read() if img2 and img2.filename else None
    img3_blob = img3.read() if img3 and img3.filename else None

    query = """
        UPDATE projetos SET titulo_projeto=%s, status_projeto=%s, descricao_projeto=%s, genero_projeto=%s,
            tecnologias_projeto=%s, colaboradores_projeto=%s,links_externos=%s"""
    valores = [titulo, status, descricao, genero, tecnologias, colaboradores, links]

    if capa_blob:
        query += ", capa_projeto=%s"
        valores.append(capa_blob)

    if img1_blob:
        query += ", img1=%s"
        valores.append(img1_blob)

    if img2_blob:
        query += ", img2=%s"
        valores.append(img2_blob)

    if img3_blob:
        query += ", img3=%s"
        valores.append(img3_blob)
    query += " WHERE id_projeto=%s"
    valores.append(id_projeto)
    cursor.execute(query, valores)
    banco.commit()
    banco.close()
    flash("Projeto atualizado com sucesso!")
    return redirect('/perfil')


@bp.get('/busca_pjt/<int:pagina>')
def busca_pjt(pagina):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    busca = request.args.get("busca", "")
    ordem = request.args.get("ordenar", "")
    por_pagina = 9
    offset = (pagina - 1) * por_pagina
    sql = """
        SELECT p.id_projeto, p.titulo_projeto, p.descricao_projeto, u.nome_usuario
        FROM projetos p JOIN usuarios u ON p.id_usuario = u.id_usuario WHERE 1=1
        """
    params = []
    if busca:
        sql += " AND (p.titulo_projeto ILIKE %s OR p.descricao_projeto ILIKE %s)"
        params.append(f"%{busca}%")
        params.append(f"%{busca}%")
    if ordem == "crescente":
        sql += " ORDER BY p.titulo_projeto ASC"
    elif ordem == "decrescente":
        sql += " ORDER BY p.titulo_projeto DESC"
    else:
        sql += " ORDER BY p.id_projeto DESC"
    sql += " LIMIT %s OFFSET %s"
    params.append(por_pagina)
    params.append(offset)
    cursor.execute(sql, params)
    projetos = cursor.fetchall()
    sql_count = """
        SELECT COUNT(*) FROM projetos p JOIN usuarios u ON p.id_usuario = u.id_usuario WHERE 1=1
        """
    params_count = []
    if busca:
        sql_count += " AND (p.titulo_projeto ILIKE %s OR p.descricao_projeto ILIKE %s)"
        params_count.append(f"%{busca}%")
        params_count.append(f"%{busca}%")
    cursor.execute(sql_count, params_count)
    total = cursor.fetchone()[0]
    total_paginas = (total + por_pagina - 1) // por_pagina
    banco.close()
    return render_template(
        "busca_pjt.html",
        projetos=projetos,
        pagina=pagina,
        total_paginas=total_paginas,
        busca=busca,
        total_resultados=total,
        ordem=ordem,
        titulo = f"Resultado da busca por '{busca}':" if busca else "Todos os projetos",
        subtitulo = f"encontrou {total} resultado(s)" if busca else "Navegue por todos eles"
    )


@bp.get('/projeto/<int:id_projeto>')
def visualizar_projeto(id_projeto):
    if 'Usuario_Logado' not in session:
        return redirect('/login')
    banco = ligar_banco()
    cursor = banco.cursor()
    cursor.execute("""
        SELECT id_projeto, titulo_projeto, status_projeto, descricao_projeto, genero_projeto,
                tecnologias_projeto, colaboradores_projeto, links_externos
        FROM projetos WHERE id_projeto = %s;
        """, (id_projeto,))
    projeto = cursor.fetchone()
    banco.close()
    if not projeto:
        return "Projeto não encontrado.", 404
    return render_template('pagina_individual_pjt.html', projeto=projeto)