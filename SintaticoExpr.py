import Lexico
import Bril.AST as AST

def get_classe_contexto(ambiente):
    curr = ambiente
    while curr is not None:
        if hasattr(curr, "getClasse") and curr.getClasse():
            c = curr.getClasse()
            return c.nome if hasattr(c, "nome") else c
        curr = getattr(curr, "pai", None)
    return "Main"

def eh_subtipo(tipo_A, tipo_B, ambiente=None):
    classe_atual = get_classe_contexto(ambiente)
        
    if tipo_A == "SELF_TYPE": tipo_A = classe_atual
    if tipo_B == "SELF_TYPE": tipo_B = classe_atual
    
    if tipo_A == tipo_B: return True
    if tipo_B == "Object": return True

    import Sintatico
    descritor = Sintatico.descritor
    
    atual = descritor.buscarClasse(tipo_A)
    while atual is not None:
        if atual.pai == tipo_B: return True
        if atual.pai is None: break
        atual = descritor.buscarClasse(atual.pai)
        
    return False

def menor_ancestral_comum(tipo_A, tipo_B, ambiente):
    if tipo_A == tipo_B: 
        return tipo_A
    
    classe_atual = get_classe_contexto(ambiente)
    if tipo_A == "SELF_TYPE": tipo_A = classe_atual
    if tipo_B == "SELF_TYPE": tipo_B = classe_atual

    import Sintatico
    descritor = Sintatico.descritor

    ancestrais_A = [tipo_A]
    atual = descritor.buscarClasse(tipo_A)
    while atual is not None and atual.pai is not None:
        ancestrais_A.append(atual.pai)
        atual = descritor.buscarClasse(atual.pai)
    if "Object" not in ancestrais_A:
        ancestrais_A.append("Object")

    atual_nome = tipo_B
    atual = descritor.buscarClasse(tipo_B)
    while atual_nome is not None:
        if atual_nome in ancestrais_A:
            return atual_nome
        if atual is not None and atual.pai is not None:
            atual_nome = atual.pai
            atual = descritor.buscarClasse(atual.pai)
        else:
            break
            
    return "Object"

def mensagemErro(token, token_esperado):
    linha = getattr(Lexico, "num_linha", "?")
    print(f"Erro Sintático (Linha {linha}): Esperado '{token_esperado}' mas recebeu '{token['valor']}' do tipo '{token['tipo']}'")

def linhaErro():
    return getattr(Lexico, "num_linha", "?")

def sintaticoExpr(ambiente):
    return sintaticoAtrib(ambiente)

def sintaticoAtrib(ambiente):
    erro, token, tipo_esq, no_esq = sintaticoLogico(ambiente)
    if erro: return True, token, "Object", None

    proximo = Lexico.peek()
    if proximo["valor"] == "<-":
        if not isinstance(no_esq, AST.NoVariavel):
            print(f"Erro Sintático (Linha {linhaErro()}): O lado esquerdo da atribuição deve ser uma variável.")
            return True, token, "Object", None
            
        nome_id = no_esq.nome
        tipo_var = ambiente.buscarPai(nome_id)
        if not tipo_var:
            print(f"Erro Semântico (Linha {linhaErro()}): Variável '{nome_id}' não declarada neste escopo.")
            return True, token, "Object", None

        Lexico.lexico()
        
        erro, token_expr, tipo_expr, no_expr = sintaticoAtrib(ambiente)
        if erro: return True, token_expr, "Object", None

        if not eh_subtipo(tipo_expr, tipo_var, ambiente):
            print(f"Erro Semântico (Linha {linhaErro()}): Tipo '{tipo_expr}' não pode ser atribuído a '{nome_id}' do tipo '{tipo_var}'.")
            return True, token_expr, "Object", None

        no_atrib = AST.NoAtribuicao(nome_id, no_expr)
        return False, token_expr, tipo_expr, no_atrib

    return False, token, tipo_esq, no_esq

def sintaticoLogico(ambiente):
    token = Lexico.peek()
    if token["tipo"] == "PR" and token["valor"] == "not":
        Lexico.lexico()
        erro, token, tipo, no_sub = sintaticoLogico(ambiente)
        if erro: return True, token, "Object", None
        if tipo != "Bool":
            print(f"Erro Semântico (Linha {linhaErro()}): Operador 'not' espera Bool, mas recebeu '{tipo}'.")
            return True, token, "Object", None
        return False, token, "Bool", AST.NoNegacao(no_sub)
    return sintaticoComp(ambiente)

def sintaticoComp(ambiente):
    erro, token, tipo_esq, no_esq = sintaticoSomaSub(ambiente)
    if erro: return True, token, "Object", None

    proximo = Lexico.peek()
    if proximo["tipo"] == "Operador" and proximo["valor"] in ["<", "<=", "="]:
        op = proximo["valor"]
        Lexico.lexico()
        erro, token, tipo_dir, no_dir = sintaticoSomaSub(ambiente)
        if erro: return True, token, "Object", None

        if op in ["<", "<="]:
            if tipo_esq != "Int" or tipo_dir != "Int":
                print(f"Erro Semântico (Linha {linhaErro()}): Operador '{op}' exige operandos do tipo Int, recebeu '{tipo_esq}' e '{tipo_dir}'.")
                return True, token, "Object", None
        elif op == "=":
            tipos_basicos = ["Int", "Bool", "String"]
            if (tipo_esq in tipos_basicos or tipo_dir in tipos_basicos) and tipo_esq != tipo_dir:
                print(f"Erro Semântico (Linha {linhaErro()}): Comparação '=' entre tipos básicos diferentes ('{tipo_esq}' e '{tipo_dir}').")
                return True, token, "Object", None

        no_comp = AST.NoOperacao(op, no_esq, no_dir)
        return False, token, "Bool", no_comp

    return False, token, tipo_esq, no_esq

def sintaticoSomaSub(ambiente):
    erro, token, tipo_esq, no_esq = sintaticoMultDiv(ambiente)
    if erro: return True, token, "Object", None

    while True:
        proximo = Lexico.peek()
        if proximo["tipo"] == "Operador" and proximo["valor"] in ["+", "-"]:
            op = proximo["valor"]
            Lexico.lexico()
            erro, token, tipo_dir, no_dir = sintaticoMultDiv(ambiente)
            if erro: return True, token, "Object", None

            if tipo_esq != "Int" or tipo_dir != "Int":
                print(f"Erro Semântico (Linha {linhaErro()}): Operador '{op}' exige tipo Int, recebeu '{tipo_esq}' e '{tipo_dir}'.")
                return True, token, "Object", None

            no_esq = AST.NoOperacao(op, no_esq, no_dir)
            tipo_esq = "Int"
        else:
            break
    return False, token, tipo_esq, no_esq

def sintaticoMultDiv(ambiente):
    erro, token, tipo_esq, no_esq = sintaticoUnario(ambiente)
    if erro: return True, token, "Object", None

    while True:
        proximo = Lexico.peek()
        if proximo["tipo"] == "Operador" and proximo["valor"] in ["*", "/"]:
            op = proximo["valor"]
            Lexico.lexico()
            erro, token, tipo_dir, no_dir = sintaticoUnario(ambiente)
            if erro: return True, token, "Object", None

            if tipo_esq != "Int" or tipo_dir != "Int":
                print(f"Erro Semântico (Linha {linhaErro()}): Operador '{op}' exige tipo Int, recebeu '{tipo_esq}' e '{tipo_dir}'.")
                return True, token, "Object", None

            no_esq = AST.NoOperacao(op, no_esq, no_dir)
            tipo_esq = "Int"
        else:
            break
    return False, token, tipo_esq, no_esq

def sintaticoUnario(ambiente):
    token = Lexico.peek()
    if token["tipo"] == "Operador" and token["valor"] == "~":
        Lexico.lexico()
        erro, token, tipo, no_sub = sintaticoUnario(ambiente)
        if erro: return True, token, "Object", None
        if tipo != "Int":
            print(f"Erro Semântico (Linha {linhaErro()}): Operador '~' exige Int, recebeu '{tipo}'.")
            return True, token, "Object", None
        return False, token, "Int", AST.NoInversao(no_sub)

    if token["tipo"] == "PR" and token["valor"] == "isvoid":
        Lexico.lexico()
        erro, token, tipo, no_sub = sintaticoUnario(ambiente)
        if erro: return True, token, "Object", None
        return False, token, "Bool", AST.NoIsVoid(no_sub)

    return sintaticoDespacho(ambiente)

def sintaticoDespacho(ambiente):
    erro, token, tipo_alvo, no_alvo = sintaticoTermo(ambiente)
    if erro: return True, token, "Object", None

    while True:
        proximo = Lexico.peek()
        if proximo["valor"] == ".":
            Lexico.lexico()
            token_id = Lexico.lexico()
            if token_id["tipo"] != "ID":
                mensagemErro(token_id, "ID")
                return True, token_id, "Object", None

            nome_metodo = token_id["valor"]

            token_abre = Lexico.lexico()
            if token_abre["valor"] != "(":
                mensagemErro(token_abre, "(")
                return True, token_abre, "Object", None

            argumentos = []
            nos_args = []
            if Lexico.peek()["valor"] != ")":
                while True:
                    erro, token, tipo_arg, no_arg = sintaticoExpr(ambiente)
                    if erro: return True, token, "Object", None
                    argumentos.append(tipo_arg)
                    nos_args.append(no_arg)

                    if Lexico.peek()["valor"] == ",":
                        Lexico.lexico()
                    else:
                        break

            token_fecha = Lexico.lexico()
            if token_fecha["valor"] != ")":
                mensagemErro(token_fecha, ")")
                return True, token_fecha, "Object", None

            classe_contexto = tipo_alvo
            if classe_contexto == "SELF_TYPE":
                classe_contexto = get_classe_contexto(ambiente)

            import Sintatico
            descritor = Sintatico.descritor
            c_obj = descritor.buscarClasse(classe_contexto)
            if not c_obj:
                print(f"Erro Semântico (Linha {linhaErro()}): Classe '{classe_contexto}' não encontrada no descritor.")
                return True, token_fecha, "Object", None

            metodo_obj = c_obj.buscarMetodoPai(nome_metodo, descritor)
            if not metodo_obj:
                print(f"Erro Semântico (Linha {linhaErro()}): Método '{nome_metodo}' não existe na classe '{classe_contexto}'.")
                return True, token_fecha, "Object", None

            if len(argumentos) != len(metodo_obj.parametros):
                print(f"Erro Semântico (Linha {linhaErro()}): Método '{nome_metodo}' espera {len(metodo_obj.parametros)} args.")
                return True, token_fecha, "Object", None

            for i, (arg_rec, arg_esp) in enumerate(zip(argumentos, metodo_obj.parametros)):
                if not eh_subtipo(arg_rec, arg_esp, ambiente):
                    print(f"Erro Semântico (Linha {linhaErro()}): Argumento {i+1} do método '{nome_metodo}' esperava '{arg_esp}'.")
                    return True, token_fecha, "Object", None

            tipo_retorno = metodo_obj.tipo
            if tipo_retorno == "SELF_TYPE":
                tipo_retorno = tipo_alvo

            no_alvo = AST.NoChamadaMetodo(no_alvo, nome_metodo, nos_args)
            tipo_alvo = tipo_retorno

        elif proximo["valor"] == "@":
            Lexico.lexico()
            token_type = Lexico.lexico()
            if token_type["tipo"] != "TYPE":
                mensagemErro(token_type, "TYPE")
                return True, token_type, "Object", None

            tipo_estatico = token_type["valor"]
            if not eh_subtipo(tipo_alvo, tipo_estatico, ambiente):
                print(f"Erro Semântico (Linha {linhaErro()}): Tipo estático inválido.")
                return True, token_type, "Object", None

            token_ponto = Lexico.lexico()
            if token_ponto["valor"] != ".":
                mensagemErro(token_ponto, ".")
                return True, token_ponto, "Object", None

            token_id = Lexico.lexico()
            if token_id["tipo"] != "ID":
                mensagemErro(token_id, "ID")
                return True, token_id, "Object", None

            nome_metodo = token_id["valor"]

            token_abre = Lexico.lexico()
            if token_abre["valor"] != "(":
                mensagemErro(token_abre, "(")
                return True, token_abre, "Object", None

            argumentos = []
            nos_args = []
            if Lexico.peek()["valor"] != ")":
                while True:
                    erro, token, tipo_arg, no_arg = sintaticoExpr(ambiente)
                    if erro: return True, token, "Object", None
                    argumentos.append(tipo_arg)
                    nos_args.append(no_arg)

                    if Lexico.peek()["valor"] == ",":
                        Lexico.lexico()
                    else:
                        break

            token_fecha = Lexico.lexico()
            if token_fecha["valor"] != ")":
                mensagemErro(token_fecha, ")")
                return True, token_fecha, "Object", None

            import Sintatico
            descritor = Sintatico.descritor
            c_obj = descritor.buscarClasse(tipo_estatico)

            metodo_obj = c_obj.buscarMetodoPai(nome_metodo, descritor)
            if not metodo_obj:
                print(f"Erro Semântico (Linha {linhaErro()}): Método '{nome_metodo}' não existe estaticamente.")
                return True, token_fecha, "Object", None

            tipo_retorno = metodo_obj.tipo
            if tipo_retorno == "SELF_TYPE":
                tipo_retorno = tipo_alvo

            no_alvo = AST.NoChamadaMetodo(no_alvo, nome_metodo, nos_args, tipo_estatico)
            tipo_alvo = tipo_retorno
        else:
            break

    return False, token, tipo_alvo, no_alvo

def sintaticoTermo(ambiente):
    token = Lexico.lexico()

    if token["tipo"] == "Numero":
        return False, token, "Int", AST.NoConstante("Int", int(token["valor"]))

    if token["tipo"] == "String":
        return False, token, "String", AST.NoConstante("String", token["valor"])

    if token["tipo"] == "PR" and token["valor"] in ["true", "false"]:
        val = True if token["valor"] == "true" else False
        return False, token, "Bool", AST.NoConstante("Bool", val)

    if token["tipo"] == "ID":
        nome_id = token["valor"]
        
        if Lexico.peek()["valor"] == "(":
            Lexico.lexico()
            argumentos = []
            nos_args = []
            if Lexico.peek()["valor"] != ")":
                while True:
                    erro, token, tipo_arg, no_arg = sintaticoExpr(ambiente)
                    if erro: return True, token, "Object", None
                    argumentos.append(tipo_arg)
                    nos_args.append(no_arg)
                    if Lexico.peek()["valor"] == ",":
                        Lexico.lexico()
                    else:
                        break

            token_fecha = Lexico.lexico()
            if token_fecha["valor"] != ")":
                mensagemErro(token_fecha, ")")
                return True, token_fecha, "Object", None

            classe_atual = get_classe_contexto(ambiente)
            import Sintatico
            descritor = Sintatico.descritor
            c_obj = descritor.buscarClasse(classe_atual)
            
            metodo_obj = c_obj.buscarMetodoPai(nome_id, descritor) if c_obj else None
            if not metodo_obj:
                print(f"Erro Semântico (Linha {linhaErro()}): Método implícito '{nome_id}' não existe.")
                return True, token_fecha, "Object", None

            tipo_retorno = metodo_obj.tipo
            if tipo_retorno == "SELF_TYPE":
                tipo_retorno = "SELF_TYPE"

            no_self = AST.NoVariavel("self")
            return False, token_fecha, tipo_retorno, AST.NoChamadaMetodo(no_self, nome_id, nos_args)

        tipo_var = ambiente.buscarPai(nome_id)
        if not tipo_var:
            print(f"Erro Semântico (Linha {linhaErro()}): Variável '{nome_id}' não declarada neste escopo.")
            return True, token, "Object", None
        return False, token, tipo_var, AST.NoVariavel(nome_id)

    if token["tipo"] == "PR" and token["valor"] == "if":
        erro, token, tipo_cond, no_cond = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None
        if tipo_cond != "Bool":
            print(f"Erro Semântico (Linha {linhaErro()}): Condição do 'if' deve ser Bool, mas recebeu '{tipo_cond}'.")
            return True, token, "Object", None

        token_then = Lexico.lexico()
        if token_then["valor"] != "then":
            mensagemErro(token_then, "then")
            return True, token_then, "Object", None

        erro, token, tipo_then, no_then = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None

        token_else = Lexico.lexico()
        if token_else["valor"] != "else":
            mensagemErro(token_else, "else")
            return True, token_else, "Object", None

        erro, token, tipo_else, no_else = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None

        token_fi = Lexico.lexico()
        if token_fi["valor"] != "fi":
            mensagemErro(token_fi, "fi")
            return True, token_fi, "Object", None

        tipo_juncao = menor_ancestral_comum(tipo_then, tipo_else, ambiente)

        no_if = AST.NoSe(no_cond, no_then, no_else)
        return False, token_fi, tipo_juncao, no_if

    if token["tipo"] == "PR" and token["valor"] == "while":
        erro, token, tipo_cond, no_cond = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None
        if tipo_cond != "Bool":
            print(f"Erro Semântico (Linha {linhaErro()}): Condição do 'while' deve ser Bool.")
            return True, token, "Object", None

        token_loop = Lexico.lexico()
        if token_loop["valor"] != "loop":
            mensagemErro(token_loop, "loop")
            return True, token_loop, "Object", None

        erro, token, tipo_corpo, no_corpo = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None

        token_pool = Lexico.lexico()
        if token_pool["valor"] != "pool":
            mensagemErro(token_pool, "pool")
            return True, token_pool, "Object", None

        no_while = AST.NoWhile(no_cond, no_corpo)
        return False, token_pool, "Object", no_while

    if token["valor"] == "{":
        bloco_nos = []
        tipo_bloco = "Object"
        while True:
            erro, token, tipo_bloco, no_expr = sintaticoExpr(ambiente)
            if erro: return True, token, "Object", None
            bloco_nos.append(no_expr)

            token_pv = Lexico.lexico()
            if token_pv["valor"] != ";":
                mensagemErro(token_pv, ";")
                return True, token_pv, "Object", None

            if Lexico.peek()["valor"] == "}":
                break

        token_fecha = Lexico.lexico()
        return False, token_fecha, tipo_bloco, AST.NoBloco(bloco_nos)

    if token["tipo"] == "PR" and token["valor"] == "let":
        from Semantico.Ambiente import Ambiente
        ambiente_let = Ambiente(ambiente)
        ligacoes = []

        while True:
            token_id = Lexico.lexico()
            if token_id["tipo"] != "ID":
                mensagemErro(token_id, "ID")
                return True, token_id, "Object", None

            nome_var = token_id["valor"]
            if nome_var == "self":
                print("Erro Semântico (Linha {linhaErro()}): 'self' não pode ser vinculado.")
                return True, token_id, "Object", None

            token_dp = Lexico.lexico()
            if token_dp["valor"] != ":":
                mensagemErro(token_dp, ":")
                return True, token_dp, "Object", None

            token_type = Lexico.lexico()
            if token_type["tipo"] != "TYPE":
                mensagemErro(token_type, "TYPE")
                return True, token_type, "Object", None
            tipo_declarado = token_type["valor"]

            no_init = None
            if Lexico.peek()["valor"] == "<-":
                Lexico.lexico()
                erro, token, tipo_init, no_init = sintaticoExpr(ambiente_let)
                if erro: return True, token, "Object", None
                if not eh_subtipo(tipo_init, tipo_declarado, ambiente_let):
                    print(f"Erro Semântico (Linha {linhaErro()}): Inicialização inválida no let.")
                    return True, token, "Object", None

            ambiente_let.addVariavel(nome_var, tipo_declarado)
            ligacoes.append((nome_var, tipo_declarado, no_init))

            if Lexico.peek()["valor"] == ",":
                Lexico.lexico()
            else:
                break

        token_in = Lexico.lexico()
        if token_in["valor"] != "in":
            mensagemErro(token_in, "in")
            return True, token_in, "Object", None

        erro, token, tipo_corpo, no_corpo = sintaticoExpr(ambiente_let)
        if erro: return True, token, "Object", None

        no_let = AST.NoLet(ligacoes, no_corpo)
        return False, token, tipo_corpo, no_let

    if token["tipo"] == "PR" and token["valor"] == "case":
        erro, token, tipo_case, no_alvo = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None

        token_of = Lexico.lexico()
        if token_of["valor"] != "of":
            mensagemErro(token_of, "of")
            return True, token_of, "Object", None

        tipos_ramos = []
        tipos_declarados_ramos = set()
        ramos_ast = []

        from Semantico.Ambiente import Ambiente
        while True:
            token_id = Lexico.lexico()
            if token_id["tipo"] != "ID":
                mensagemErro(token_id, "ID")
                return True, token_id, "Object", None

            nome_var = token_id["valor"]

            token_dp = Lexico.lexico()
            if token_dp["valor"] != ":":
                mensagemErro(token_dp, ":")
                return True, token_dp, "Object", None

            token_type = Lexico.lexico()
            if token_type["tipo"] != "TYPE":
                mensagemErro(token_type, "TYPE")
                return True, token_type, "Object", None
            tipo_ramo_decl = token_type["valor"]

            if tipo_ramo_decl in tipos_declarados_ramos:
                print(f"Erro Semântico (Linha {linhaErro()}): Tipo duplicado.")
                return True, token_type, "Object", None
            tipos_declarados_ramos.add(tipo_ramo_decl)

            token_seta = Lexico.lexico()
            if token_seta["valor"] != "=>":
                mensagemErro(token_seta, "=>")
                return True, token_seta, "Object", None

            ambiente_ramo = Ambiente(ambiente)
            ambiente_ramo.addVariavel(nome_var, tipo_ramo_decl)

            erro, token, tipo_expr_ramo, no_expr_ramo = sintaticoExpr(ambiente_ramo)
            if erro: return True, token, "Object", None
            tipos_ramos.append(tipo_expr_ramo)
            ramos_ast.append((nome_var, tipo_ramo_decl, no_expr_ramo))

            token_pv = Lexico.lexico()
            if token_pv["valor"] != ";":
                mensagemErro(token_pv, ";")
                return True, token_pv, "Object", None

            if Lexico.peek()["valor"] == "esac":
                break

        token_esac = Lexico.lexico()
        if token_esac["valor"] != "esac":
            mensagemErro(token_esac, "esac")
            return True, token_esac, "Object", None

        import Sintatico
        descritor = Sintatico.descritor
        tipo_resultado = tipos_ramos[0]
        for t in tipos_ramos[1:]:
            tipo_resultado = menor_ancestral_comum(tipo_resultado, t, ambiente)

        no_case = AST.NoCase(no_alvo, ramos_ast)
        return False, token_esac, tipo_resultado, no_case

    if token["tipo"] == "PR" and token["valor"] == "new":
        token_type = Lexico.lexico()
        if token_type["tipo"] != "TYPE":
            mensagemErro(token_type, "TYPE")
            return True, token_type, "Object", None

        tipo_novo = token_type["valor"]
        return False, token_type, tipo_novo, AST.NoNovo(tipo_novo)

    if token["valor"] == "(":
        erro, token, tipo, no_sub = sintaticoExpr(ambiente)
        if erro: return True, token, "Object", None

        token_fecha = Lexico.lexico()
        if token_fecha["valor"] != ")":
            mensagemErro(token_fecha, ")")
            return True, token_fecha, "Object", None
        return False, token_fecha, tipo, no_sub

    mensagemErro(token, "Expressão Válida")
    return True, token, "Object", None