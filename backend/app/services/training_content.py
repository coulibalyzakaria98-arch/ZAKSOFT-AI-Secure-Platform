"""Static training content: quizzes and a phishing-detection simulation.

Content lives in code rather than the database because it's editorial,
versioned material — the same reason scanner header rules live in
scanner.py rather than a table.
"""

QUIZZES = [
    {
        "id": "phishing",
        "title": "Reconnaître le Phishing",
        "icon": "🎣",
        "description": "Identifier les emails et messages malveillants",
        "questions": [
            {
                "q": "Qu'est-ce que le phishing ?",
                "opts": [
                    "Une technique de pêche",
                    "Un type d'antivirus",
                    "Une arnaque qui usurpe l'identité d'une entité légitime",
                    "Un langage de programmation",
                ],
                "correct": 2,
                "exp": "Le phishing trompe l'utilisateur en se faisant passer pour une entité de confiance (banque, fournisseur, collègue).",
            },
            {
                "q": "Quel est le signe le plus fiable d'un email de phishing ?",
                "opts": [
                    "Il contient une pièce jointe",
                    "Il crée un sentiment d'urgence et demande une action immédiate",
                    "Il est écrit en français",
                    "Il vient d'une adresse professionnelle",
                ],
                "correct": 1,
                "exp": "L'urgence artificielle (\"votre compte sera fermé dans 24h\") est une technique classique pour empêcher la victime de vérifier calmement.",
            },
            {
                "q": "Que faire si vous recevez un email suspect demandant vos identifiants ?",
                "opts": [
                    "Cliquer sur le lien pour vérifier",
                    "Répondre en demandant plus d'informations",
                    "Ne jamais entrer d'identifiants via un lien email — se rendre directement sur le site officiel",
                    "Transférer l'email à tous ses contacts",
                ],
                "correct": 2,
                "exp": "Toujours accéder aux services sensibles en tapant l'adresse vous-même ou via un favori, jamais via un lien reçu par email.",
            },
        ],
    },
    {
        "id": "passwords-mfa",
        "title": "Mots de passe forts & MFA",
        "icon": "🔐",
        "description": "Authentification robuste et double facteur",
        "questions": [
            {
                "q": "Que signifie MFA / 2FA ?",
                "opts": [
                    "Mon Fichier Autorisé",
                    "Authentification Multi-Facteurs",
                    "Mode Full Access",
                    "Maintenance For Apps",
                ],
                "correct": 1,
                "exp": "L'authentification multi-facteurs ajoute une preuve supplémentaire (code SMS, app d'authentification) au mot de passe.",
            },
            {
                "q": "Quelle est la pratique la plus sûre pour les mots de passe ?",
                "opts": [
                    "Utiliser le même mot de passe partout pour s'en souvenir",
                    "Un mot de passe unique et long par service, géré par un gestionnaire de mots de passe",
                    "Changer son mot de passe tous les jours",
                    "Utiliser son nom et sa date de naissance",
                ],
                "correct": 1,
                "exp": "La réutilisation est le risque numéro un : une fuite sur un site compromet tous les autres comptes utilisant le même mot de passe.",
            },
            {
                "q": "Un attaquant a votre mot de passe mais pas votre téléphone. Que se passe-t-il avec le MFA activé ?",
                "opts": [
                    "Il peut quand même se connecter",
                    "La connexion est bloquée sans le second facteur",
                    "Le compte est supprimé automatiquement",
                    "Cela dépend du navigateur",
                ],
                "correct": 1,
                "exp": "C'est exactement le rôle du MFA : un mot de passe volé seul ne suffit plus à accéder au compte.",
            },
        ],
    },
    {
        "id": "network-https",
        "title": "Sécurité des réseaux & HTTPS",
        "icon": "🌐",
        "description": "VPN, Wi-Fi public, chiffrement des communications",
        "questions": [
            {
                "q": "Quel protocole protège les communications web ?",
                "opts": ["HTTP", "FTP", "HTTPS (TLS/SSL)", "SMTP"],
                "correct": 2,
                "exp": "HTTPS utilise TLS/SSL pour chiffrer les échanges entre le navigateur et le serveur, empêchant leur lecture en clair.",
            },
            {
                "q": "Pourquoi éviter les transactions sensibles sur un Wi-Fi public non protégé ?",
                "opts": [
                    "Le Wi-Fi public est toujours plus lent",
                    "Un attaquant sur le même réseau peut intercepter le trafic non chiffré",
                    "Cela consomme plus de batterie",
                    "Ce n'est pas un vrai risque si le site a un cadenas",
                ],
                "correct": 1,
                "exp": "Sur un réseau partagé non sécurisé, une personne malveillante peut intercepter les données échangées si elles ne sont pas chiffrées de bout en bout.",
            },
            {
                "q": "À quoi sert un VPN ?",
                "opts": [
                    "Accélérer la connexion internet",
                    "Chiffrer et faire transiter le trafic via un tunnel sécurisé",
                    "Remplacer un antivirus",
                    "Bloquer uniquement les publicités",
                ],
                "correct": 1,
                "exp": "Un VPN crée un tunnel chiffré entre l'appareil et un serveur, protégeant le trafic des regards indiscrets sur le réseau local.",
            },
        ],
    },
    {
        "id": "web-app-security",
        "title": "Sécurité des applications web",
        "icon": "🛡️",
        "description": "Vulnérabilités courantes côté développement",
        "questions": [
            {
                "q": "Qu'est-ce qu'une attaque par injection SQL ?",
                "opts": [
                    "Insère du code malveillant dans une requête SQL",
                    "Un virus qui supprime votre base de données",
                    "Un spam envoyé par email",
                    "Une attaque physique",
                ],
                "correct": 0,
                "exp": "Une injection SQL insère du code malveillant dans les requêtes de base de données. Protégez-vous avec des requêtes préparées.",
            },
            {
                "q": "Qu'est-ce qu'une attaque XSS ?",
                "opts": [
                    "Un chiffrement renforcé",
                    "L'injection de script malveillant exécuté dans le navigateur d'une victime",
                    "Un type de pare-feu",
                    "Une extension de navigateur",
                ],
                "correct": 1,
                "exp": "Le Cross-Site Scripting (XSS) injecte du JavaScript malveillant qui s'exécute dans le navigateur d'un autre utilisateur.",
            },
            {
                "q": "Pourquoi ne jamais exposer de clé API dans le code JavaScript côté client ?",
                "opts": [
                    "Cela ralentit le site",
                    "N'importe qui peut la lire dans le code source du navigateur et l'utiliser",
                    "Ce n'est pas un problème si le site est en HTTPS",
                    "Les navigateurs bloquent automatiquement les clés API",
                ],
                "correct": 1,
                "exp": "Tout code envoyé au navigateur est lisible par l'utilisateur — une clé API ou un secret qui s'y trouve est considéré comme public.",
            },
        ],
    },
]

PHISHING_SIMULATIONS = [
    {
        "id": "invoice-urgent",
        "title": "Email de facture urgente",
        "sender_name": "Service Facturation",
        "sender_email": "support@paypa1-secure.com",
        "subject": "⚠️ Action requise : votre paiement a échoué",
        "body": (
            "Bonjour,\n\n"
            "Nous n'avons pas pu traiter votre dernier paiement. Votre compte sera "
            "suspendu sous 24 heures si vous ne mettez pas à jour vos informations "
            "immédiatement.\n\n"
            "Cliquez ici pour vérifier votre compte : http://paypa1-secure.com/verify-now\n\n"
            "Merci de votre compréhension,\nL'équipe Support"
        ),
        "is_phishing": True,
        "red_flags": [
            "Le domaine 'paypa1-secure.com' remplace le 'l' par un '1' — typosquatting classique",
            "Sentiment d'urgence artificiel (\"24 heures\", \"immédiatement\")",
            "Salutation générique (\"Bonjour\") au lieu du nom réel du destinataire",
            "Lien qui ne pointe pas vers le domaine officiel du vrai service",
        ],
    },
]


def get_quiz_summaries() -> list[dict]:
    return [
        {
            "id": q["id"],
            "title": q["title"],
            "icon": q["icon"],
            "description": q["description"],
            "question_count": len(q["questions"]),
        }
        for q in QUIZZES
    ]


def get_quiz(quiz_id: str) -> dict | None:
    return next((q for q in QUIZZES if q["id"] == quiz_id), None)


def get_phishing_simulation(sim_id: str) -> dict | None:
    return next((s for s in PHISHING_SIMULATIONS if s["id"] == sim_id), None)


def get_phishing_simulation_summaries() -> list[dict]:
    return [{"id": s["id"], "title": s["title"]} for s in PHISHING_SIMULATIONS]
