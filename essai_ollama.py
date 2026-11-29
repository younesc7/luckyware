import ollama

reponse = ollama.chat(
    model="qwen3.5:9b",
    messages=[{"role": "user", "content": "Dis bonjour en une phrase."}],
    think=False,
)
print(reponse["message"]["content"])
