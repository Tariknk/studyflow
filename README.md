# StudyFlow

Gestionnaire de tâches destiné aux étudiants, permettant d'organiser son travail et ses révisions par matière, avec priorités, deadlines, suivi de progression, système d'XP et un "stress meter" avertissant l'utilisateur lorsqu'une tâche ou une deadline devient urgente.

## Fonctionnalités

- Création, modification et suppression de tâches
- Priorités (Faible / Moyenne / Haute) et dates limites
- Organisation par matière, avec filtres
- Tri des tâches par deadline ou priorité
- Suivi de progression (barre de complétion)
- Système d'XP et de niveaux
- Stress meter basé sur l'urgence des deadlines
- Badge "En retard" pour les tâches dont la deadline est dépassée
- Comptes utilisateurs (inscription / connexion), chaque étudiant a ses propres tâches

## Prérequis

- Python 3.x installé
- Un navigateur web

## Installation

1. Cloner le dépôt :
   ```bash
   git clone <url-du-repo>
   cd StudyFlow
   ```

2. Installer les dépendances Python :
   ```bash
   cd Backend
   pip install -r requirements.txt
   ```

## Lancement

⚠️ Le backend doit être lancé **avant** d'ouvrir le frontend, sinon le site ne pourra pas charger ou enregistrer les tâches.

### 1. Lancer le backend

```bash
cd Backend
python app.py
```

Le serveur Flask démarre sur `http://127.0.0.1:5000`. La base de données `tasks.db` est créée automatiquement au premier lancement.

Laisser ce terminal ouvert tant que vous utilisez le site.

### 2. Lancer le frontend

Ouvrir le fichier `Frontend/landing.html` dans votre navigateur (double-clic, ou via une extension type Live Server).

> Astuce : ouvrez toujours le frontend de la même manière (toujours en double-clic, ou toujours via le même serveur local). Le navigateur stocke la session de connexion par origine — mélanger les deux peut vous déconnecter de façon inattendue.

## Utilisation

1. Créer un compte depuis la page d'accueil
2. Se connecter
3. Ajouter des tâches (titre, matière, priorité, deadline)
4. Modifier ou supprimer une tâche via les boutons dédiés
5. Trier ses tâches par deadline ou priorité
6. Suivre sa progression, son niveau XP et son niveau de stress depuis le tableau de bord

## Structure du projet

```
StudyFlow/
├── Backend/
│   ├── app.py             # API Flask + base de données SQLite
│   └── requirements.txt
├── Frontend/
│   ├── landing.html       # Page d'accueil
│   ├── login.html         # Connexion
│   ├── signup.html        # Inscription
│   ├── index.html         # Tableau de bord
│   ├── style.css          # Styles
│   └── script.js          # Logique frontend
├── .gitignore
└── README.md
```

## Stack technique

- **Backend** : Python, Flask, SQLite
- **Frontend** : HTML, CSS, JavaScript (vanilla)
