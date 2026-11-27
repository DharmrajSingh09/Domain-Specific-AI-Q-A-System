# Natural Language Processing (NLP) Domain Knowledge Base

## 1. Text Preprocessing, Tokenization, and Vectorization

### Tokenization and Subword Algorithms
Tokenization is the foundational process of breaking raw text into smaller units called tokens, such as words, subwords, or characters. Common tokenization approaches include whitespace and punctuation splitting, rule-based word tokenization, and modern subword tokenization algorithms like Byte-Pair Encoding (BPE), WordPiece, and SentencePiece. Subword tokenization dynamically balances vocabulary size and out-of-vocabulary words by merging frequent character pairs iteratively.

### Stemming vs Lemmatization
Stemming and lemmatization both reduce inflected words to a root form, but use completely different methodologies:
- Stemming is a crude heuristic rule-based process that chops off word suffixes to produce root stems, which often results in non-existent words, such as chopping 'studies' to 'studi'.
- Lemmatization uses vocabulary dictionaries, morphological analysis, and Part-of-Speech tagging to return the proper dictionary base form or lemma of a word, converting 'studies' correctly to 'study'.

### TF-IDF (Term Frequency-Inverse Document Frequency)
TF-IDF is a statistical numerical weighting metric used to evaluate how important a word is to a document within a larger corpus:
- Term Frequency (TF) measures how frequently a local term appears in a document.
- Inverse Document Frequency (IDF) measures how rare a term is across the entire corpus, penalizing extremely common words like 'the' or 'and'.
Multiplying TF by IDF gives high scores to words that are frequent in a specific document but rare across the overall corpus.

### Word Embeddings vs One-Hot Encoding
- One-Hot Encoding represents words as sparse, orthogonal vectors where each word is an independent dimension with a value of 1 and 0s everywhere else, completely failing to capture semantic similarity.
- Word Embeddings (such as Word2Vec and GloVe) represent words as dense, low-dimensional continuous vector spaces where semantically similar words are positioned close together based on the distributional hypothesis.

### Word2Vec (Skip-gram vs CBOW) and GloVe
- Word2Vec is a neural network model with two architectures: Continuous Bag of Words (CBOW) predicts a target word given its surrounding context words, while Skip-gram predicts surrounding context words given a target word.
- GloVe (Global Vectors for Word Representation) is an unsupervised model that combines global matrix factorization techniques with local context window methods by training on word-word co-occurrence probability ratios across the entire corpus.

---

## 2. Recurrent Architectures, Seq2Seq, and Attention

### RNNs, LSTMs, and the Vanishing Gradient Problem
Recurrent Neural Networks (RNNs) process sequential text step-by-step by maintaining a hidden state, but struggle with long sequences due to the vanishing and exploding gradient problem caused by repeated weight multiplications via the backpropagation-through-time chain rule. Long Short-Term Memory (LSTM) networks solve this by introducing a linear Cell State acting as a conveyor belt and three gating mechanisms—the forget gate, input gate, and output gate—to regulate information flow and preserve gradients over long sequences.

### Encoder-Decoder (Seq2Seq) Architecture with Attention
The Encoder-Decoder (Seq2Seq) architecture uses an encoder RNN to compress an input text sequence into a fixed-size context vector and a decoder RNN to generate the target sequence. However, compressing long sequences into a single fixed vector creates an information bottleneck. The Attention Mechanism resolves this by allowing the decoder to dynamically compute alignment weights and focus directly on relevant encoder hidden states at every generation step.

---

## 3. The Transformer Architecture and Self-Attention

### Self-Attention and Multi-Head Attention
- Self-Attention computes representations of a sequence by relating different positions of a single input sequence to one another using Query (Q), Key (K), and Value (V) matrices derived via linear projections, calculating scaled dot-product attention weights to capture contextual relationships regardless of word distance.
- Multi-Head Attention runs the self-attention mechanism multiple times in parallel across different learned linear projection subspaces (heads), allowing the model to jointly attend to information from different representation perspectives simultaneously.

### Positional Encoding
Unlike RNNs that process tokens sequentially, Transformers process entire text sequences in parallel using permutation-invariant self-attention layers. Because attention has no inherent notion of word order, Positional Encodings—such as fixed sinusoidal functions or learned embeddings—are added directly to input token embeddings to inject absolute and relative positional order information.

### Encoder-only, Decoder-only, and Encoder-Decoder Transformers
- Encoder-Only Models (such as BERT): Use bidirectional self-attention to process entire sentences simultaneously, making them ideal for understanding tasks like classification, named entity recognition, and extractive question answering.
- Decoder-Only Models (such as GPT): Use causal masked self-attention where future tokens are masked out, making them ideal for autoregressive text generation and open-ended dialogue.
- Encoder-Decoder Models (such as T5 and BART): Combine both full encoder and causal decoder architectures, making them ideal for sequence-to-sequence tasks like translation and abstractive summarization.

### BERT and Autoregressive Language Models
- BERT Pre-training: Trained via self-supervision using Masked Language Modeling (MLM), where 15% of input tokens are masked and predicted using bidirectional context, alongside Next Sentence Prediction.
- Autoregressive Models (GPT): Trained via causal language modeling to predict the probability distribution of the next token given all preceding context tokens in a left-to-right manner.

---

## 4. Text Generation, Decoding Strategies, and Fine-Tuning

### Decoding Strategies: Greedy, Beam Search, Temperature, Top-K, and Top-P
- Greedy Decoding: Selects the single highest-probability token at each generation step, which is fast but can produce repetitive or suboptimal text.
- Beam Search: Retains the top-K candidate sequences (beam width) at each step to explore a broader search tree and find a higher cumulative probability sequence.
- Temperature: Scales logits before softmax scaling to control output randomness (higher temperature flattens the distribution for more creativity, lower temperature sharpens it for determinism).
- Top-K Sampling: Restricts token sampling exclusively to the K most likely candidate tokens.
- Top-P (Nucleus) Sampling: Dynamically selects the smallest set of tokens whose cumulative probability exceeds probability threshold P.

### Fine-Tuning, PEFT, and LoRA
- Full Fine-Tuning: Updates all model parameters of a pre-trained LLM on task-specific data, requiring massive GPU memory.
- Parameter-Efficient Fine-Tuning (PEFT) and LoRA (Low-Rank Adaptation): Freezes original pre-trained model weights and injects small, trainable rank decomposition matrices into the Transformer attention layers, drastically reducing the number of trainable parameters and GPU memory overhead.

---

## 5. Advanced NLP Paradigms: RAG, RLHF, and Evaluation

### Retrieval-Augmented Generation (RAG)
Retrieval-Augmented Generation enhances LLM responses by querying an external vector database for relevant documentation chunks matching a user query, and injecting those retrieved snippets into the prompt context to ground the response in factual data and reduce hallucinations.

### RLHF and DPO
- Reinforcement Learning from Human Feedback (RLHF): Aligns LLMs with human preferences by training a reward model on human comparisons and optimizing the LLM policy using Proximal Policy Optimization (PPO).
- Direct Preference Optimization (DPO): Optimizes the policy directly on preference dataset pairs without needing to train a separate reward model.

### NLP Tasks: NER, POS Tagging, Syntactic Parsing, and Sentiment Analysis
- Named Entity Recognition (NER): Locates and classifies named entities in text into categories like persons, organizations, and locations, evaluated using span-level F1-score.
- Part-of-Speech (POS) Tagging: Assigns grammatical word classes (nouns, verbs, adjectives) to words based on context.
- Syntactic Parsing: Analyzes grammatical sentence structure using constituency phrase trees or dependency head-dependent arcs.
- Sentiment Analysis: Determines whether text expresses positive, negative, or neutral emotional polarity.

### Summarization, Machine Translation, Topic Modeling, and Perplexity
- Text Summarization: Extractive summarization selects key sentences directly from source text, while abstractive summarization generates rephrased summaries using language models.
- Machine Translation & BLEU: Translates text across languages using NMT encoder-decoder models, evaluated using the BLEU n-gram overlap precision score.
- Topic Modeling (LDA): Latent Dirichlet Allocation is an unsupervised probabilistic model discovering abstract topics across document corpora.
- Perplexity: An intrinsic evaluation metric measuring how well a probability model predicts text samples, calculated as exponentiated cross-entropy loss where lower perplexity is better.

### Semantic Similarity, Zero-Shot Learning, and Advanced Architectures
- Semantic Textual Similarity (STS) & SBERT: Measures meaning overlap using sentence embeddings generated via Siamese network architectures like Sentence-BERT.
- Zero-Shot and Few-Shot Learning: LLMs performing tasks without task-specific training using instructions (zero-shot) or a few exemplars (few-shot).
- Prefix Tuning and Prompt Tuning: PEFT methods prepending trainable continuous vector prefixes or virtual tokens to Transformer layers or inputs while freezing base models.
- Quantization (PTQ/QAT) & Knowledge Distillation: Compressing model memory footprint via lower-bit precision (INT8/INT4) or training smaller student models from teacher models.
- Mixture of Experts (MoE) & Evaluation Benchmarks: Routing tokens dynamically to subnetworks (experts) to scale parameter capacity, evaluated on benchmarks like MMLU, GSM8K, and HumanEval.
- Text Preprocessing, N-grams, Smoothing, and Hallucination Mitigation: Normalizing text pipelines, Markov assumption n-gram modeling, Laplace smoothing for zero probabilities, and mitigating LLM hallucinations using RAG and RLHF.