class CozitopiaError(Exception):
    pass


class DocFormatError(CozitopiaError):
    pass


class NotADocsRepoError(CozitopiaError):
    pass


class SupabaseError(CozitopiaError):
    pass


class MermaidError(CozitopiaError):
    pass
