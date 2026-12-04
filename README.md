# LorisAI

## Etat du Readme
Le Readme est en cours d'élaboration

## Présentation du projet
LorisAI est une suite web d'assistants personnels d'intelligence artificielle codée en Python. 
Le but est de pouvoir disposer d'un espace centralisé pour mes besoins quotidiens, de développement et en bureautique.

L'avantage de LorisAI réside principalement dans le fait qu'il propose 3 espaces spécialisés, adaptés selon les besoins de l'utilisateur :
* **Chat (`/lorisai`) :** Assistant polyvalent et factuel pour les questions du quotidien, équipé d'une **mémoire permanente** par utilisateur.
* **Coding (`/coding`) :** Espace dédié au développement multi-langages avec génération de code formaté et coloration syntaxique.
* **Working (`/work`) :** Assistant éditorial et bureautique à température basse (`0.1`) avec règles anti-hallucination, capable d'extraire, résumer et corriger des documents (`.pdf`, `.docx`, `.odt`, `.txt`) ainsi que des **PDF scannés** via un modèle Vision.

De plus, les données sensibles telles que les comptes utilisateurs, les conversations, la mémoire permanente et les documents uploadés sont stockées exclusivement dans une base de données locale et ne sont jamais partagées.

## Aperçu / Captures d'écran

### Interface principale
![Interface principale de LorisAI](assets/images/LorisAI_Chat.png)

### Mode Développement
![Interface de code de LorisAI](assets/images/LorisAI_Coding.png)

### Mode Travail/Bureautique
![Interface de travail de LorisAI](assets/images/LorisAI_Working.png)

## Fonctionnalités principales

### Mode Chat
Le mode chat est l'interface utilisée pour discuter de choses diverses et variées avec LorisAI. Il peut s'agir de poser des questions banales telles que "Qui est l'acteur principal du film Terminator ?" ou encore "Comment faire un gâteau au chocolat ?"

Le but est de fournir aux utilisateurs un espace direct dédié aux questions quotidiennes.

De plus, cet espace permet d'envoyer des images que LorisAI pourra analyser. Les images envoyées sont visibles en cliquant sur le bouton "Fichiers" dans "Espaces". Les images ne sont consultables que par l'utilisateur qui les a envoyées.

Voici un exemple de réponses données par LorisAI :
![Prompt de chat de LorisAI](assets/images/LorisAI_ChatPrompt.png)

### Mode Coding
Le mode Coding est une interface dédiée aux utilisateurs qui sont dans le monde de l'informatique, ou qui désirent simplement s'essayer à la programmation.

Le modèle utilisé a une vaste connaissance en informatique, comme le stipule cette capture d'écran :
![Prompt de connaissances informatiques de LorisAI](assets/images/LorisAI_KnowledgePrompt.png)

### Mode Working
Le mode Working est l'interface dédiée aux tâches bureautiques classiques. Ici, on peut envoyer un texte de mail et demander de l'améliorer, envoyer un fichier et lui demander de l'analyser et/ou de le corriger.

Lorsqu'un fichier est envoyé sans prompt, LorisAI se contentera d'analyser le fichier et de révéler ce qu'il contient à l'utilisateur comme le montre cette capture d'écran :
![Fichier envoyé sans prompt LorisAI](assets/images/LorisAI_FileOnly.png)

Lorsqu'un fichier est envoyé avec un prompt demandant un ajustement ou une correction, LorisAI renverra une version corrigée ou améliorée du contenu, comme le montre cette capture d'écran
![Fichier envoyé avec prompt LorisAI](assets/images/LorisAI_FileWithPrompt.png)

## Architecture & Technologies utilisées


### Modèles IA

## Structure du projet

## Installation et configuration

### Prérequis

### Étapes d'installation

### Variables d'environnement (.env)

## Utilisation

## Sécurité

## Licence