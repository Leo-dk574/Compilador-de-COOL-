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

    erro, no_programa = Sintatico.sintaticoProgram()

    if erro:
        return

    if no_programa is not None:
        print("\nIniciando Geração de Código BRIL...")
        
        gerador = GeradorBRIL()
        
        try:
            no_programa.gerar_bril(gerador, ambiente=None, descritor=Sintatico.descritor)
            
            gerador.finalizar_funcao()
            
            gerador.salvar_json(caminho_saida)
            print(f"Arquivo BRIL gerado em: {caminho_saida}")
            
        except Exception as e:
            print(f"Falha durante a geração de código BRIL: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()