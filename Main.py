import sys
import json
import Sintatico
from Bril.Gerador import GeradorBRIL

def main():
    if len(sys.argv) < 2:
        print("Uso: py Main.py <numero_do_exemplo>")
        return

    numero = sys.argv[1]
    caminho_entrada = f"Exemplos/Ex{numero}.txt"
    caminho_saida = f"Exemplos/Ex{numero}.json"

    try:
        Sintatico.Lexico.arquivoOpen(caminho_entrada)
    except FileNotFoundError:
        print(f"Arquivo {caminho_entrada} não encontrado.")
        return

    # Executa o compilador (Passagem 1 e Passagem 2)
    # Agora recebemos o status de erro e a AST montada (no_programa)
    erro, no_programa = Sintatico.sintaticoProgram()

    if erro:
        print("[ERRO] Compilação interrompida devido a erros no código fonte.")
        return

    if no_programa is not None:
        print("\n[INFO] Iniciando Geração de Código BRIL...")
        
        # Instancia o gerador de código que você criou
        gerador = GeradorBRIL()
        
        try:
            # Dispara a geração percorrendo a AST a partir do nó raiz (NoPrograma)
            # Passamos o gerador e o descritor global preenchido pelo Sintatico
            no_programa.gerar_bril(gerador, ambiente=None, descritor=Sintatico.descritor)
            
            # Finaliza a última função se houver alguma pendente no contexto do gerador
            gerador.finalizar_funcao()
            
            # Salva o arquivo JSON final compilado
            gerador.salvar_json(caminho_saida)
            print(f"[SUCESSO] Arquivo BRIL gerado com sucesso em: {caminho_saida}")
            
        except Exception as e:
            print(f"[ERRO CRÍTICO] Falha durante a geração de código BRIL: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()