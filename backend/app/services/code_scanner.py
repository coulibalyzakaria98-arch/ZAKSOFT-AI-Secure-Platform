"""Regex-based vulnerability detection for pasted source code.

Deliberately simple pattern matching, not a real static analyzer
(no AST, no data-flow) — good enough to flag the most common,
demo-relevant issues per language without a heavy new dependency.
"""
import re

# language -> [(pattern, level, title, description)]
PATTERNS: dict[str, list[tuple[str, str, str, str]]] = {
    "python": [
        (r"\beval\s*\(", "critical", "Utilisation de eval()",
         "eval() exécute du code Python arbitraire — vecteur d'injection si l'entrée vient d'un utilisateur."),
        (r"\bexec\s*\(", "critical", "Utilisation de exec()",
         "exec() exécute du code Python arbitraire, même risque que eval()."),
        (r"""(execute|cursor\.execute)\s*\(\s*f['"]""", "critical", "Requête SQL construite par f-string",
         "Une f-string dans une requête SQL permet l'injection — utilisez des requêtes préparées avec des paramètres."),
        (r"""(execute|cursor\.execute)\s*\([^,)]*\+""", "critical", "Requête SQL construite par concaténation",
         "La concaténation de chaînes dans une requête SQL permet l'injection — utilisez des requêtes préparées."),
        (r"\bpickle\.loads?\s*\(", "warning", "Désérialisation avec pickle",
         "pickle.load(s) peut exécuter du code arbitraire sur des données non fiables."),
        (r"subprocess\.\w+\([^)]*shell\s*=\s*True", "warning", "subprocess avec shell=True",
         "shell=True expose à l'injection de commande si l'entrée n'est pas strictement contrôlée."),
    ],
    "javascript": [
        (r"\beval\s*\(", "critical", "Utilisation de eval()",
         "eval() exécute du code JavaScript arbitraire — vecteur d'injection si les données viennent d'une source externe."),
        (r"new\s+Function\s*\(", "critical", "new Function()",
         "Équivalent d'eval() — exécute du code arbitraire construit dynamiquement."),
        (r"document\.write\s*\(", "warning", "document.write()",
         "Peut introduire une faille XSS si le contenu inséré vient d'une source non fiable."),
        (r"\.innerHTML\s*=", "warning", "Affectation à innerHTML",
         "innerHTML non échappé est un vecteur XSS classique — préférez textContent ou une lib qui échappe automatiquement."),
        (r"localStorage\.setItem\([^,]*,[^)]*password", "warning", "Mot de passe dans localStorage",
         "Les données sensibles stockées côté client sont lisibles par tout script exécuté sur la page."),
    ],
    "php": [
        (r"\beval\s*\(", "critical", "Utilisation de eval()",
         "eval() exécute du code PHP arbitraire."),
        (r"(mysqli_query|->query)\s*\([^,)]*\.\s*\$", "critical", "Requête SQL construite par concaténation",
         "Utilisez des requêtes préparées (mysqli/PDO) pour éviter l'injection SQL."),
        (r"\$_(GET|POST|REQUEST)\[", "warning", "Entrée utilisateur ($_GET/$_POST) utilisée",
         "Vérifiez que cette valeur est validée/échappée avant usage (filter_var, htmlspecialchars, requêtes préparées)."),
    ],
}

GENERIC_PATTERNS: list[tuple[str, str, str, str]] = [
    (r"""(api[_-]?key|secret|password)\s*=\s*['"][A-Za-z0-9_\-]{8,}['"]""", "critical",
     "Secret potentiellement codé en dur",
     "Une clé API, un secret ou un mot de passe en clair dans le code est considéré comme public dès que le code est partagé ou versionné."),
]

SUPPORTED_LANGUAGES = set(PATTERNS.keys())


def analyze_code(code: str, language: str) -> list[dict]:
    rules = PATTERNS.get(language.lower(), []) + GENERIC_PATTERNS
    lines = code.splitlines()
    findings = []
    for pattern, level, title, desc in rules:
        regex = re.compile(pattern, re.IGNORECASE)
        for i, line in enumerate(lines, start=1):
            if regex.search(line):
                findings.append({"level": level, "title": title, "desc": desc, "line": i})
    return findings
