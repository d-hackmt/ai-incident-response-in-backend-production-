# Ollama with the AI models already inside the image.
# Why bake them in? So a new GPU machine can answer right away, without
# downloading gigabytes first. (Bigger image, but faster and more reliable starts.)
FROM ollama/ollama:latest

ENV OLLAMA_HOST=0.0.0.0:8080 \
    OLLAMA_MODELS=/models \
    OLLAMA_KEEP_ALIVE=-1

# main brain (4.7 GB) · backup brain + exam judge (2 GB) · text-to-numbers for the cache (0.3 GB)
RUN ollama serve & sleep 5 && \
    ollama pull qwen2.5:7b-instruct && \
    ollama pull llama3.2:3b && \
    ollama pull nomic-embed-text

ENTRYPOINT ["ollama", "serve"]
