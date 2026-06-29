class No:
    def gerar_bril(self, gerador, ambiente, descritor):
        pass

class NoPrograma(No):
    def __init__(self, classes):
        self.classes = classes

    def gerar_bril(self, gerador, ambiente, descritor):
        # Mapeia e gera todas as funções e estruturas globais do programa
        for classe in self.classes:
            classe.gerar_bril(gerador, ambiente, descritor)
        return None

class NoClasse(No):
    def __init__(self, nome, pai, features):
        self.nome = nome
        self.pai = pai
        self.features = features

    def gerar_bril(self, gerador, ambiente, descritor):
        # Processa cada feature (atributos e métodos) dentro da classe
        for feature in self.features:
            feature.gerar_bril(gerador, ambiente, descritor)
        return None

class NoMetodo(No):
    def __init__(self, nome, parametros, tipo_retorno, corpo):
        self.nome = nome
        self.parametros = parametros  # Lista de tuplas (nome, tipo)
        self.tipo_retorno = tipo_retorno
        self.corpo = corpo

    def gerar_bril(self, gerador, ambiente, descritor):
        nome_funcao = "main" if self.nome == "main" else f"{self.nome}"
        
        argumentos_bril = []
        for p_nome, p_tipo in self.parametros:
            tipo_bril = "bool" if p_tipo == "Bool" else "int"
            argumentos_bril.append({"name": p_nome, "type": tipo_bril})
            
        tipo_ret_bril = "int" if self.tipo_retorno != "Bool" else "bool"
        
        gerador.iniciar_funcao(nome_funcao, argumentos_bril, tipo_ret_bril)
        
        # --- RESOLUÇÃO REAL DE ESCOPO DE ATRIBUTOS (SEM MÁSCARAS) ---
        if ambiente and descritor:
            nome_classe_atual = ambiente.getClasse()
            if nome_classe_atual:
                # Procura o objeto classe correspondente na sua TabelaDescritores
                classe_obj = descritor.buscarClasse(nome_classe_atual)
                if classe_obj:
                    # Percorre os atributos locais definidos na classe
                    for attr_nome, attr_tipo in classe_obj.atributos.items():
                        # Garante que não vai sobrescrever um parâmetro do método que tenha o mesmo nome
                        if not any(arg["name"] == attr_nome for arg in argumentos_bril):
                            tipo_bril_attr = "bool" if attr_tipo == "Bool" else "int"
                            val_padrao = False if attr_tipo == "Bool" else 0
                            gerador.adicionar_instrucao({
                                "op": "const", 
                                "type": tipo_bril_attr, 
                                "dest": attr_nome, 
                                "value": val_padrao
                            })

        temp_fim = self.corpo.gerar_bril(gerador, ambiente, descritor)
        
        if temp_fim:
            gerador.adicionar_instrucao({"op": "ret", "args": [temp_fim]})
        else:
            temp_zero = gerador.novo_temp()
            gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_zero, "value": 0})
            gerador.adicionar_instrucao({"op": "ret", "args": [temp_zero]})
            
        gerador.finalizar_funcao()
        return None

class NoAtributo(No):
    def __init__(self, nome, tipo, inicializacao):
        self.nome = nome
        self.tipo = tipo
        self.inicializacao = inicializacao

    def gerar_bril(self, gerador, ambiente, descritor):
        # Atributos de classe globais ou inicializações default fora de métodos
        if self.inicializacao:
            temp_init = self.inicializacao.gerar_bril(gerador, ambiente, descritor)
            tipo_bril = "bool" if self.tipo == "Bool" else "int"
            gerador.adicionar_instrucao({"op": "id", "type": tipo_bril, "dest": self.nome, "args": [temp_init]})
        return None

class NoConstante(No):
    def __init__(self, tipo, valor):
        self.tipo = tipo
        self.valor = valor

    def gerar_bril(self, gerador, ambiente, descritor):
        temp = gerador.novo_temp()
        if self.tipo == "Int":
            gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp, "value": int(self.valor)})
        elif self.tipo == "Bool":
            gerador.adicionar_instrucao({"op": "const", "type": "bool", "dest": temp, "value": bool(self.valor)})
        else:
            gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp, "value": 0})
        return temp

class NoVariavel(No):
    def __init__(self, nome):
        self.nome = nome

    def gerar_bril(self, gerador, ambiente, descritor):
        return self.nome

class NoAtribuicao(No):
    def __init__(self, nome, expressao):
        self.nome = nome
        self.expressao = expressao

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_expr = self.expressao.gerar_bril(gerador, ambiente, descritor)
        
        # --- CONSULTA DINÂMICA AO SEU AMBIENTE ---
        tipo_cool = "Int" # Fallback seguro
        if ambiente:
            tipo_encontrado = ambiente.buscarPai(self.nome)
            if tipo_encontrado:
                tipo_cool = tipo_encontrado
                
        tipo_bril = "bool" if tipo_cool == "Bool" else "int"
        
        gerador.adicionar_instrucao({"op": "id", "type": tipo_bril, "dest": self.nome, "args": [temp_expr]})
        return self.nome

class NoOperacao(No):
    def __init__(self, operador, esq, dir):
        self.operador = operador
        self.esq = esq
        self.dir = dir

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_esq = self.esq.gerar_bril(gerador, ambiente, descritor)
        temp_dir = self.dir.gerar_bril(gerador, ambiente, descritor)
        temp_res = gerador.novo_temp()
        
        mapa_ops = {
            "+": ("add", "int"),
            "-": ("sub", "int"),
            "*": ("mul", "int"),
            "/": ("div", "int"),
            "<": ("lt", "bool"),
            "<=": ("le", "bool"),
            "=": ("eq", "bool")
        }
        
        op_bril, tipo_retorno = mapa_ops.get(self.operador, ("add", "int"))
        gerador.adicionar_instrucao({
            "op": op_bril, 
            "type": tipo_retorno, 
            "dest": temp_res, 
            "args": [temp_esq, temp_dir]
        })
        return temp_res

class NoNegacao(No):
    def __init__(self, expressao):
        self.expressao = expressao

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_expr = self.expressao.gerar_bril(gerador, ambiente, descritor)
        temp_res = gerador.novo_temp()
        gerador.adicionar_instrucao({"op": "not", "type": "bool", "dest": temp_res, "args": [temp_expr]})
        return temp_res

class NoInversao(No):
    def __init__(self, expressao):
        self.expressao = expressao

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_expr = self.expressao.gerar_bril(gerador, ambiente, descritor)
        temp_zero = gerador.novo_temp()
        temp_res = gerador.novo_temp()
        gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_zero, "value": 0})
        gerador.adicionar_instrucao({"op": "sub", "type": "int", "dest": temp_res, "args": [temp_zero, temp_expr]})
        return temp_res

class NoIsVoid(No):
    def __init__(self, expressao):
        self.expressao = expressao

    def gerar_bril(self, gerador, ambiente, descritor):
        self.expressao.gerar_bril(gerador, ambiente, descritor)
        temp_res = gerador.novo_temp()
        gerador.adicionar_instrucao({"op": "const", "type": "bool", "dest": temp_res, "value": False})
        return temp_res

class NoSe(No):
    def __init__(self, condicao, ramo_then, ramo_else):
        self.condicao = condicao
        self.ramo_then = ramo_then
        self.ramo_else = ramo_else

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_cond = self.condicao.gerar_bril(gerador, ambiente, descritor)
        
        label_then = gerador.nova_label("if_then").lstrip('.')
        label_else = gerador.nova_label("if_else").lstrip('.')
        label_fim = gerador.nova_label("if_fim").lstrip('.')
        temp_res = gerador.novo_temp()

        gerador.adicionar_instrucao({
            "op": "br", 
            "args": [temp_cond], 
            "labels": [label_then, label_else]
        })

        gerador.adicionar_label(label_then)
        temp_res_then = self.ramo_then.gerar_bril(gerador, ambiente, descritor)
        if temp_res_then:
            gerador.adicionar_instrucao({"op": "id", "type": "int", "dest": temp_res, "args": [temp_res_then]})
        gerador.adicionar_instrucao({"op": "jmp", "labels": [label_fim]})

        gerador.adicionar_label(label_else)
        temp_res_else = self.ramo_else.gerar_bril(gerador, ambiente, descritor)
        if temp_res_else:
            gerador.adicionar_instrucao({"op": "id", "type": "int", "dest": temp_res, "args": [temp_res_else]})
        gerador.adicionar_instrucao({"op": "jmp", "labels": [label_fim]})

        gerador.adicionar_label(label_fim)
        return temp_res

class NoWhile(No):
    def __init__(self, condicao, corpo):
        self.condicao = condicao
        self.corpo = corpo

    def gerar_bril(self, gerador, ambiente, descritor):
        label_cond = gerador.nova_label("while_cond").lstrip('.')
        label_corpo = gerador.nova_label("while_corpo").lstrip('.')
        label_fim = gerador.nova_label("while_fim").lstrip('.')

        gerador.adicionar_label(label_cond)
        temp_cond = self.condicao.gerar_bril(gerador, ambiente, descritor)

        gerador.adicionar_instrucao({
            "op": "br", 
            "args": [temp_cond], 
            "labels": [label_corpo, label_fim]
        })

        gerador.adicionar_label(label_corpo)
        self.corpo.gerar_bril(gerador, ambiente, descritor)
        gerador.adicionar_instrucao({"op": "jmp", "labels": [label_cond]})

        gerador.adicionar_label(label_fim)
        
        temp_res = gerador.novo_temp()
        gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_res, "value": 0})
        return temp_res

class NoBloco(No):
    def __init__(self, expressoes):
        self.expressoes = expressoes

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_res = None
        for expr in self.expressoes:
            temp_res = expr.gerar_bril(gerador, ambiente, descritor)
        return temp_res

class NoLet(No):
    def __init__(self, ligacoes, corpo):
        self.ligacoes = ligacoes
        self.corpo = corpo

    def gerar_bril(self, gerador, ambiente, descritor):
        for nome_var, tipo_decl, no_init in self.ligacoes:
            if no_init is not None:
                temp_init = no_init.gerar_bril(gerador, ambiente, descritor)
                gerador.adicionar_instrucao({"op": "id", "type": "int", "dest": nome_var, "args": [temp_init]})
            else:
                val_padrao = 0 if tipo_decl != "Bool" else False
                tipo_bril = "bool" if tipo_decl == "Bool" else "int"
                gerador.adicionar_instrucao({"op": "const", "type": tipo_bril, "dest": nome_var, "value": val_padrao})
        
        return self.corpo.gerar_bril(gerador, ambiente, descritor)

class NoCase(No):
    def __init__(self, expressao, ramos):
        self.expressao = expressao
        self.ramos = ramos # Lista de tuplas (nome_var, tipo_ramo, expr_ramo)

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_alvo = self.expressao.gerar_bril(gerador, ambiente, descritor)
        temp_res = gerador.novo_temp()
        
        # Identifica o tipo do alvo através do Ambiente
        tipo_alvo = "Int"
        if ambiente:
            tipo_encontrado = ambiente.buscarPai(temp_alvo)
            if tipo_encontrado:
                tipo_alvo = tipo_encontrado

        label_fim_case = gerador.nova_label("case_fim").lstrip('.')

        # Processa TODOS os ramos declarados no case do COOL de forma sequencial
        for i, (nome_var, tipo_ramo, expr_ramo) in enumerate(self.ramos):
            label_proximo_ramo = gerador.nova_label(f"case_ramo_{i+1}").lstrip('.')
            
            # Validação de tipo: Verifica se o tipo_alvo é igual ao ramo
            # Ou se herda dele (usando a estrutura da sua árvore de Descritores se necessário)
            eh_compativel = (tipo_alvo == tipo_ramo)
            
            if descritor:
                classe_alvo_obj = descritor.buscarClasse(tipo_alvo)
                # Sobe na árvore de herança (pai) para verificar compatibilidade
                atual = classe_alvo_obj
                while atual is not None:
                    if atual.nome == tipo_ramo:
                        eh_compativel = True
                        break
                    atual = descritor.buscarClasse(atual.pai) if atual.pai else None

            if eh_compativel:
                # Se for compatível, faz o binding para a variável local do ramo
                tipo_bril_var = "bool" if tipo_ramo == "Bool" else "int"
                gerador.adicionar_instrucao({"op": "id", "type": tipo_bril_var, "dest": nome_var, "args": [temp_alvo]})
                
                # Executa o corpo interno deste ramo específico
                temp_expr_ramo = expr_ramo.gerar_bril(gerador, ambiente, descritor)
                
                if temp_expr_ramo:
                    gerador.adicionar_instrucao({"op": "id", "type": "int", "dest": temp_res, "args": [temp_expr_ramo]})
                
                # Salta imediatamente para o fim do esac, ignorando testes subsequentes
                gerador.adicionar_instrucao({"op": "jmp", "labels": [label_fim_case]})
            else:
                # Se falhar no tipo, salta para avaliar o próximo ramo da cadeia
                gerador.adicionar_instrucao({"op": "jmp", "labels": [label_proximo_ramo]})
            
            gerador.adicionar_label(label_proximo_ramo)

        gerador.adicionar_label(label_fim_case)
        return temp_res

class NoNovo(No):
    def __init__(self, tipo):
        self.tipo = tipo

    def gerar_bril(self, gerador, ambiente, descritor):
        temp_res = gerador.novo_temp()
        gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_res, "value": 0})
        return temp_res

class NoChamadaMetodo(No):
    def __init__(self, alvo, metodo, argumentos, tipo_estatico=None):
        self.alvo = alvo
        self.metodo = metodo
        self.argumentos = argumentos
        self.tipo_estatico = tipo_estatico

    def gerar_bril(self, gerador, ambiente, descritor):
        # Avalia o alvo da chamada (ex: o objeto 'm' em m.fatorial(5))
        if self.alvo:
            self.alvo.gerar_bril(gerador, ambiente, descritor)
        
        # Avalia cada argumento passado e armazena os temporários gerados
        args_temps = []
        for arg in self.argumentos:
            args_temps.append(arg.gerar_bril(gerador, ambiente, descritor))
            
        temp_res = gerador.novo_temp()
        
        # Mapeamento de funções nativas de Entrada/Saída (I/O) do COOL
        if self.metodo == "out_int":
            if len(args_temps) > 0:
                gerador.adicionar_instrucao({"op": "print", "args": [args_temps[0]]})
            gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_res, "value": 0})
        elif self.metodo == "out_string":
            gerador.adicionar_instrucao({"op": "const", "type": "int", "dest": temp_res, "value": 0})
            gerador.adicionar_instrucao({"op": "print", "args": [temp_res]})
        else:
            # --- CORREÇÃO: CHAMADA DE FUNÇÃO REAL NO BRIL ---
            # Como o BRIL nativo é procedural, invocamos a função pelo nome do método.
            gerador.adicionar_instrucao({
                "op": "call",
                "type": "int",           # Força tipo de retorno 'int' comum para matemática
                "dest": temp_res,        # Temporário que receberá o valor de retorno
                "funcs": [self.metodo],  # Nome do método chamado (ex: "fatorial")
                "args": args_temps       # Lista de argumentos coletados
            })
            
        return temp_res