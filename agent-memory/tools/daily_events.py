from pydantic import BaseModel, Field
from typing import List

class DailyEvents(BaseModel):
    """
    Identifica e registra eventos diários para salvar em uma planilha.
    
    O 'docstring' (esta descrição) é MUITO IMPORTANTE.
    O GPT-4o lê esta descrição para entender O QUE esta ferramenta faz e QUANDO usá-la.
    """
    
    # O 'Field' (campo) também usa sua descrição para guiar a IA
    date: str = Field(
        description="Data em que os eventos ocorreram no formato DD/MM/YYYY"
        # A descrição diz à IA qual formato de data ela deve extrair do texto.
    )
        
    events: List[str] = Field(
        description="Lista de eventos identificados no dia"
        # A IA entenderá que deve agrupar os eventos em uma lista de strings.
    )