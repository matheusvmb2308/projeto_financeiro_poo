class ErroDeDominio(Exception):
    """Base dos erros de regra de negócio (não encontrado, transição inválida, etc.).

    Quem está nas bordas do sistema (menu, REST) captura esta classe para traduzir
    o erro na linguagem da interface, sem conhecer cada subclasse.
    """
