from openai import OpenAI
from dotenv import load_dotenv
from dotenv import find_dotenv
import os
from utils.record_audio import record_audio
from utils.basemodel2tool import base_model2tool
from tools.daily_events import DailyEvents
from datetime import datetime
import json

print("Iniciando o Agente de Memória...")
# Carrega as variáveis de ambiente (ex: OPENAI_API_KEY) do arquivo .env
load_dotenv(find_dotenv())

# Inicializa o cliente da OpenAI. É aqui que a API Key é usada.
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Loop principal do agente
while True:
    print("\n----- Novo Ciclo de Interação -----")
    # Tenta carregar a memória existente. Se não existir, cria uma estrutura vazia.
    try:
        memory = {
            "events": [],
            "interactions": []
        } if not os.path.exists("memory.json") else json.load(open("memory.json"))
        # print(f"Memória carregada. {len(memory['events'])} eventos, {len(memory['interactions'])} interações.")
    except Exception as e:
        print(f"Erro ao carregar 'memory.json': {e}. Usando memória vazia.")
        memory = {"events": [], "interactions": []}


    # 1. GRAVAÇÃO DE ÁUDIO
    # Chama a função que aguarda o usuário pressionar Enter para gravar
    filename_audio = record_audio()
    print(f"Áudio gravado e salvo como: {filename_audio}")

    # 2. TRANSCRIÇÃO (Whisper API)
    # Abre o arquivo de áudio gravado em modo binário ("rb")
    audio_file = open(filename_audio, "rb")
    
    # PONTO CRÍTICO DE ERRO (COMO VIMOS)
    # Esta linha faz a chamada para a API do Whisper da OpenAI para transcrever o áudio.
    # Se você receber um erro 'insufficient_quota' (429), é um problema de faturamento/créditos
    # na sua conta OpenAI, e não um erro de código.
    print("Enviando áudio para transcrição (API Whisper)...")
    transcription = client.audio.transcriptions.create(
        model="whisper-1", 
        file=audio_file,
        language="pt"
    )

    # Fecha o arquivo de áudio após a transcrição
    audio_file.close() 

    # 3. LIMPEZA
    # Remove o arquivo .wav para não ocupar espaço
    print(f"Removendo arquivo de áudio local: {filename_audio}")
    os.remove(filename_audio)

    # Extrai o texto da resposta de transcrição
    text = transcription.text
    print(f"Texto transcrito: '{text}'")

    # 4. PROCESSAMENTO (GPT-4o)
    actual_date = datetime.now().strftime("%d/%m/%Y")

    # Prepara a chamada para o modelo de chat (GPT-4o)
    # Note que estamos enviando a 'memory' atual para dar contexto ao assistente
    print("Enviando texto para processamento (API GPT-4o)...")
    completion = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "developer", "content": f"You are a helpful assistant. You are responsible for remembering events of my life. Today is {actual_date} use this as a reference to remember events. If the event occurred in a past, you should use the date to remember the event using today's date as a reference."},
        {"role": "assistant", "content": json.dumps(memory)},
        {"role": "user", "content": text}
    ],
    tool_choice="auto", # Deixa a IA decidir se usa uma ferramenta (DailyEvents)
    tools=[
        base_model2tool(DailyEvents) # Converte o Pydantic Model em uma "tool"
        ]
    )

    # 5. ANÁLISE E RESPOSTA
    # Verifica se a IA decidiu usar a ferramenta 'DailyEvents'
    if completion.choices[0].message.tool_calls:
        print("A IA decidiu usar uma ferramenta (DailyEvents).")
        for tool_call in completion.choices[0].message.tool_calls:
            if tool_call.function.name == "DailyEvents":
                # Se a ferramenta for 'DailyEvents', extrai os argumentos
                tool_args = json.loads(tool_call.function.arguments)
                daily_events = DailyEvents(**tool_args)
                
                # Salva os eventos na memória
                memory["events"].append(f"Day: {daily_events.date} - {daily_events.events}")
                
                # Prepara a resposta de confirmação
                response_text = f"Evento do dia {daily_events.date} registrado com sucesso, posso te ajudar com mais alguma coisa?"
                memory['interactions'].append(f"Human: {text}")
                memory['interactions'].append(f"Assistant: {response_text}")
                print(f"Resposta da IA: {response_text}")

    # Se a IA não usou uma ferramenta, ela provavelmente deu uma resposta em texto
    elif completion.choices[0].message.content:
        print("A IA respondeu com texto (sem usar ferramenta).")
        response_text = completion.choices[0].message.content
        memory['interactions'].append(f"Human: {text}")
        memory['interactions'].append(f"Assistant: {response_text}")
        print(f"Resposta da IA: {response_text}")
    else:
        print("A IA não retornou nem ferramenta, nem conteúdo.")

    # 6. SALVAMENTO
    # Salva o estado atualizado da memória de volta no arquivo .json
    print("Salvando memória atualizada em 'memory.json'...")
    with open("memory.json", "w", encoding='utf-8') as f:
        # 'ensure_ascii=False' garante que caracteres PT-BR (como 'ç' ou 'ã')
        # sejam salvos corretamente em vez de códigos unicode.
        json.dump(memory, f, ensure_ascii=False, indent=2)