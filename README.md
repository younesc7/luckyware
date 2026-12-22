<p align="center">
  <img src="assets/readme/banniere.svg" width="100%" alt="LuckyWare, votre conseiller PC. Python, Streamlit, Ollama en local.">
</p>

<p align="center">
  <b>Dis à Lucky ton budget et ce que tu veux faire de ton PC.</b><br>
  Il te propose une configuration complète, compatible, et t'explique pourquoi.
</p>

<p align="center">
  <img src="assets/readme/apercu.png" width="640" alt="Lucky propose un PC gaming à 1190 € pour un budget de 1200 €, avec l'explication, le tableau des composants et les points à savoir.">
</p>

<img src="assets/readme/couture.svg" width="100%" alt="">

## 🍀 Ce que fait Lucky

- **Il discute avec toi.** « 1200 € pour jouer en 1440p », « 1,5k », « et avec 1500 € ? » : tu écris comme tu parles.
- **Il s'adapte à ton usage** : gaming, création / montage, bureautique ou polyvalent.
- **Il respecte tes critères** : marque de la carte graphique, marque du processeur, quantité de RAM.
- **Il vérifie que tout va ensemble** : socket, chipset, RAM, puissance de l'alimentation, place dans le boîtier, refroidissement.
- **Il est honnête.** Les points faibles de la config sont affichés dans « À savoir », et si ton budget est trop juste, il te donne le vrai minimum.

<img src="assets/readme/couture.svg" width="100%" alt="">

## 🧵 Comment ça marche

> **Le code calcule les faits. L'IA écoute, choisit et explique.**

Une IA seule peut inventer un prix ou marier deux pièces incompatibles. Ici, elle ne choisit que parmi des configs déjà validées par le code.

<p align="center">
  <img src="assets/readme/fonctionnement.svg" width="100%" alt="Les 7 étapes. IA : Lucky t'écoute. Code : le moteur filtre et assemble, puis classe selon l'usage. IA : Lucky choisit. Code : le programme calcule les raisons. IA : Lucky explique. Code : le programme relit.">
</p>

<img src="assets/readme/couture.svg" width="100%" alt="">

## 😎 Les humeurs de Lucky

Lucky est un pin's émaillé en forme de trèfle, avec des lunettes de nerd. Il réagit à la conversation :

<table align="center">
  <tr>
    <td align="center"><img src="assets/readme/lucky-salut.svg" width="105" alt=""><br><b>Salut</b></td>
    <td align="center"><img src="assets/readme/lucky-ecoute.svg" width="105" alt=""><br><b>Écoute</b></td>
    <td align="center"><img src="assets/readme/lucky-reflechit.svg" width="105" alt=""><br><b>Réfléchit</b></td>
  </tr>
  <tr>
    <td align="center"><img src="assets/readme/lucky-content.svg" width="105" alt=""><br><b>Content</b></td>
    <td align="center"><img src="assets/readme/lucky-surpris.svg" width="105" alt=""><br><b>Surpris</b></td>
    <td align="center"><img src="assets/readme/lucky-oups.svg" width="105" alt=""><br><b>Oups</b></td>
  </tr>
</table>

<img src="assets/readme/couture.svg" width="100%" alt="">

## 🔧 Lancer le projet

Il te faut [Python](https://www.python.org/downloads/) 3.12 ou plus récent et [Ollama](https://ollama.com/download).

```bash
git clone https://github.com/younesc7/luckyware.git
cd luckyware
python -m venv .venv
```

Active l'environnement :

```bash
.venv\Scripts\activate         # Windows
source .venv/bin/activate      # macOS / Linux
```

Puis installe tout et lance l'app (Ollama doit être ouvert) :

```bash
pip install -r requirements.txt
ollama pull qwen3.5:9b
streamlit run app.py
```

Pour lancer les tests, sans Ollama : `pytest`

<details>
<summary><b>📁 Ce qu'il y a dans le dépôt</b></summary>
<br>

| Fichier | Rôle |
| --- | --- |
| `app.py` | L'interface et la conversation |
| `ia.py` | Les échanges avec Ollama et les garde-fous |
| `generateur.py` | Assemble et classe les configurations |
| `regles.py` | Les règles de compatibilité et de budget |
| `catalogue.py` + `data/` | Le catalogue : 69 composants dans 8 fichiers CSV |
| `assets/` | Lucky, le logo et les visuels |
| `test_*.py` | Les tests |

</details>

<img src="assets/readme/couture.svg" width="100%" alt="">

## 📌 À savoir

LuckyWare est un **prototype**. Les prix viennent d'un catalogue rempli à la main et ne se mettent pas à jour tout seuls : vérifie-les avant d'acheter.

<p align="center">
  <img src="assets/lucky-favicon.svg" width="64" alt=""><br>
  <sub>Fait par <a href="https://github.com/younesc7">younesc7</a></sub>
</p>
