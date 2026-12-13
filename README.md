<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/logo-dark.png">
    <img src="docs/readme/logo-light.png" alt="SchemeSetu" width="320">
  </picture>
</p>

<h3 align="center">Find the government schemes you qualify for, and how to apply.</h3>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.136-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Qdrant" src="https://img.shields.io/badge/Qdrant-vector%20search-DC244C?style=flat-square&logo=qdrant&logoColor=white">
  <img alt="Groq" src="https://img.shields.io/badge/Groq-LLM-F55036?style=flat-square">
  <img alt="Sentence Transformers" src="https://img.shields.io/badge/Sentence%20Transformers-embeddings-FFD21E?style=flat-square&logo=huggingface&logoColor=black">
  <img alt="Scrapy" src="https://img.shields.io/badge/Scrapy-crawler-60A839?style=flat-square&logo=scrapy&logoColor=white">
  <br>
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black">
  <img alt="Vite 8" src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-accounts-003B57?style=flat-square&logo=sqlite&logoColor=white">
  <img alt="LangChain" src="https://img.shields.io/badge/LangChain-chunking-1C3C3C?style=flat-square&logo=langchain&logoColor=white">
</p>

<p align="center">
  <img src="docs/readme/demo.webp" alt="A student from Gaya, Bihar answers SchemeSetu's ten questions, gets 20 scheme matches stamped with how likely she is to qualify, and asks how to apply for the top one; the answer streams in with steps and the official source" width="100%">
</p>

SchemeSetu helps people in India find the government schemes meant for them. Answer ten short questions, and it checks your details against central and state schemes, stamps each match with how likely you are to qualify, and marks every condition as met, not met or to confirm. Then ask about any scheme for the steps, documents and offices to apply, with the official sources linked. Without an AI key it still works: matching is rule-based and answers come from the curated catalogue.

## Screenshots

<table>
  <tr>
    <td colspan="2" valign="top">
      <video src="demo/schemesetu-bscc-demo.webm" poster="docs/readme/bscc-demo-poster.webp" controls muted playsinline preload="metadata" width="100%">
        <a href="demo/schemesetu-bscc-demo.webm"><img src="docs/readme/bscc-demo-poster.webp" alt="Walkthrough video: a student from Muzaffarpur finds the Bihar Student Credit Card among the matches, asks how to apply, and checks whether NIT Patna is covered" width="100%"></a>
      </video>
      <p><b>Walkthrough: the Bihar Student Credit Card</b><br>Rohit, a student from Muzaffarpur, answers the questions, finds the Bihar Student Credit Card among the matches, learns how to apply, and asks whether NIT Patna is covered.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/onboarding.webp" alt="The onboarding chat asking what the user does for a living, with twelve answer chips below">
      <p><b>Ten short questions</b><br>One tap answers most of them. A state search, a date picker and income presets handle the rest.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/review.webp" alt="A review card listing all ten answers, each with a Change link, and a Find my schemes button">
      <p><b>Check your details</b><br>Every answer in one place before the search, each one a tap away from changing.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/matches.webp" alt="Scheme cards in a sideways carousel, each with a violet 100% stamp and a list of met conditions">
      <p><b>Your matches</b><br>Sorted by how likely you are to qualify, with the score stamped on each card and every condition marked met, not met or to confirm.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/chat.webp" alt="A streamed answer explaining how to apply for DAY-NRLM, step by step, with suggested follow-up questions">
      <p><b>How to apply</b><br>Ask about any scheme for the steps, documents and offices, grounded in the catalogue and official sites, with sources linked.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/mobile.webp" alt="Three phones showing the onboarding questions, the scheme cards and an answer">
      <p><b>Made for phones</b><br>The whole flow fits a phone: large tap targets, swipeable cards, and a message box that stays above the keyboard.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/account.webp" alt="The sign-in dialog over the chat">
      <p><b>Optional sign-in</b><br>Save your details to an account, and they load on any device so you don't answer the questions again.</p>
    </td>
  </tr>
</table>

<sub>The demos and screenshots use students made up for this README: Asha Kumari from Gaya and, in the walkthrough video, Rohit Kumar from Muzaffarpur. Their matches and answers come from SchemeSetu running on its curated catalogue with AI answers on.</sub>

## Run it

```bash
cd Frontend && npm ci && npm run build
cd ../Backend && pip install -r requirements.txt
python app.py
```

Copy `Backend/.env.example` to `Backend/.env` and set `GROQ_APIKEY` for AI answers. The app opens at `http://127.0.0.1:8000` and the API docs at `/docs`. For configuration, deployment and operations, see the [production guide](docs/production.md).
