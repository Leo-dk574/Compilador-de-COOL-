import json

class GeradorBRIL:
    def __init__(self):
        self.funcoes = []
        self.contador_temp = 0
        self.contador_label = 0
        self.funcao_atual = None

    def novo_temp(self):
        """Gera um nome de variável temporária única (ex: v1, v2)."""
        self.contador_temp += 1
        return f"v{self.contador_temp}"

    def nova_label(self, prefixo="label"):
        """Gera uma label única para saltos condicionados e loops (ex: .then_1)."""
        self.contador_label += 1
        return f".{prefixo}_{self.contador_label}"

    def iniciar_funcao(self, nome, args=None, tipo_retorno=None):
        """Inicia o contexto de uma nova função global no BRIL."""
        if args is None:
            args = []
        self.funcao_atual = {
            "name": nome,
            "args": args,
            "instrs": []
        }
        if tipo_retorno and tipo_retorno != "Object":
            self.funcao_atual["type"] = self.mapear_tipo(tipo_retorno)

    def finalizar_funcao(self):
        """Finaliza a função atual e a armazena na lista de funções do programa."""
        if self.funcao_atual:
            self.funcoes.append(self.funcao_atual)
            self.funcao_atual = None

    def adicionar_instrucao(self, inst):
        """Adiciona uma instrução estruturada (dicionário) à função atual."""
        if self.funcao_atual:
            self.funcao_atual["instrs"].append(inst)

    def adicionar_label(self, label_nome):
        """Adiciona uma label de destino à sequência de instruções atual."""
        if self.funcao_atual:
            # O BRIL JSON espera a label sem o caractere '.' inicial na chave "label"
            self.funcao_atual["instrs"].append({"label": label_nome.lstrip('.')})

    def mapear_tipo(self, tipo_cool):
        """Mapeia os tipos estáticos do COOL para os tipos primitivos/ponteiros do BRIL."""
        if tipo_cool in ["Int", "int"]:
            return "int"
        elif tipo_cool in ["Bool", "bool"]:
            return "bool"
        elif tipo_cool in ["String", "Object"] or tipo_cool.startswith("ptr"):
            return "ptr<int>"  # Representação estendida de objetos/memória no BRIL
        return "int"

    def obter_programa(self):
        """Retorna a representação final do programa estruturada em dicionário."""
        return {"functions": self.funcoes}

    def salvar_json(self, caminho_arquivo):
        """Exporta o programa BRIL gerado diretamente para um arquivo JSON legível."""
        with open(caminho_arquivo, 'w', encoding='utf-8') as f:
            json.dump(self.obter_programa(), f, indent=2)