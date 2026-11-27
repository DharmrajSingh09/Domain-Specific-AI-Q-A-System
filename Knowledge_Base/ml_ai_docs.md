# Machine Learning & AI Domain Knowledge Base

## 1. Core Paradigms, Bias-Variance, and Regularization

### Supervised, Unsupervised, and Reinforcement Learning
Machine learning is broadly categorized into three core paradigms:
- Supervised Learning: Trains models on labeled input-output pairs (x, y) so the model learns to map inputs to correct target outputs, used for classification and regression.
- Unsupervised Learning: Discovers hidden structures, clusters, or underlying distributions in unlabeled data without explicit target outputs, used for clustering and dimensionality reduction.
- Reinforcement Learning: Trains an autonomous agent to make a sequence of decisions by interacting with an environment, learning an optimal policy by maximizing cumulative scalar rewards over time.

### The Bias-Variance Tradeoff
The Bias-Variance Tradeoff is a fundamental tension in machine learning governing model generalization error:
- Bias is the error introduced by overly simplistic model assumptions, leading to high training and test error known as underfitting.
- Variance is the error introduced by a model's excessive sensitivity to small fluctuations and noise in the training data, leading to low training error but high test error known as overfitting.
The goal of model tuning is to find the optimal balance point between bias and variance that minimizes total generalization error.

### Overfitting and Regularization (L1 vs L2)
Overfitting occurs when a model memorizes the noise, outliers, and specific idiosyncratic details of the training set rather than learning the generalizable underlying pattern, causing poor performance on unseen test data. It is mitigated using techniques such as cross-validation, dropout, early stopping, adding more training data, and Regularization.
- L1 Regularization (Lasso): Adds a penalty proportional to the absolute value of the model weights to the loss function (lambda times the sum of absolute weights). L1 regularization drives less important feature weights exactly to zero, effectively performing automatic feature selection and producing sparse models.
- L2 Regularization (Ridge): Adds a penalty proportional to the squared magnitude of the model weights to the loss function (lambda times the sum of squared weights). L2 regularization shrinks weight values smoothly and evenly toward zero without making them exactly zero, preventing any single feature from dominating the model.

---

## 2. Optimization, Regression, and Classification

### Gradient Descent Variants
Gradient Descent is an iterative optimization algorithm that minimizes a loss function J(theta) by updating model parameters theta in the direction opposite to the gradient of the loss with respect to the parameters, scaled by a step size called the learning rate. Its three main variants are:
1. Batch Gradient Descent: Computes the gradient of the cost function using the entire training dataset per update step, yielding a smooth convergence path but becoming computationally intractable for massive datasets.
2. Stochastic Gradient Descent (SGD): Computes the gradient using only a single randomly sampled training example per update step, resulting in noisy, fluctuating updates that can help escape local minima but causing high variance during convergence.
3. Mini-Batch Gradient Descent: The standard industry compromise that computes gradients using small, fixed-size batches of training examples (such as 32, 64, or 256 samples), combining computational vectorization efficiency with stable convergence.

### Logistic Regression and Sigmoid Function
Despite having regression in its name, Logistic Regression is a binary classification algorithm. It passes a linear combination of input features through the logistic or sigmoid function, which squashes any real-valued number into a smooth probability output strictly between 0 and 1. In other words, logistic regression applies the sigmoid function to a linear combination of inputs to output a probability between 0 and 1, modeling the log-odds or logit of class membership and optimizing parameters using binary cross-entropy loss.

### Classification Metrics: Precision, Recall, F1-Score, ROC, and AUC
- Confusion Matrix Metrics: True Positives (TP) and True Negatives (TN) represent correct predictions, while False Positives (FP, Type I error) and False Negatives (FN, Type II error) represent errors.
- Precision: The ratio of true positive predictions to all positive predictions made: Precision = TP / (TP + FP). In other words, precision measures out of all predicted positives, how many were actually positive, minimizing false positives.
- Recall (True Positive Rate): The ratio of true positives to all actual positive instances in the dataset: Recall = TP / (TP + FN). In other words, recall measures out of all actual positives, how many the model managed to capture, minimizing false negatives.
- F1-Score: The harmonic mean of Precision and Recall, calculated as 2 * (Precision * Recall) / (Precision + Recall), providing a balanced single metric for imbalanced datasets.
- ROC Curve and AUC: The Receiver Operating Characteristic (ROC) curve plots the True Positive Rate (Recall) against the False Positive Rate (1 - Specificity) across all possible classification decision thresholds. The Area Under the Curve (AUC) summarizes the curve into a single score from 0.0 to 1.0, measuring the model's overall capability to distinguish between positive and negative classes regardless of threshold.

---

## 3. Tree-Based Models, Ensembles, SVMs, and KNN

### Decision Trees, Information Gain, and Gini Impurity
Decision Trees build a flowchart-like hierarchical model by recursively splitting data based on feature thresholds to maximize node purity:
- Entropy measures the impurity or randomness of a node's class distribution.
- Information Gain measures the expected reduction in entropy achieved by partitioning data on a specific feature.
- Gini Impurity measures the probability of misclassifying a randomly chosen element if it were randomly labeled according to the distribution of labels in the node.
Splits are chosen greedily to maximize information gain or minimize Gini impurity at each node.

### Bagging vs Boosting
- Bagging (Bootstrap Aggregating): Trains multiple base decision tree learners independently and in parallel on bootstrapped resamples of the dataset, combining their predictions via majority voting for classification or averaging for regression. Bagging primarily reduces variance and prevents overfitting (exemplified by Random Forests).
- Boosting: Trains base learners sequentially rather than in parallel. Each new weak learner is trained specifically to focus on correcting the residual errors and misclassifications made by the sequence of previous models. Boosting primarily reduces bias and produces highly accurate predictive models (exemplified by AdaBoost, Gradient Boosting, and XGBoost).

### Random Forest and XGBoost
- Random Forest: An ensemble bagging model that builds hundreds of decision trees using bootstrap samples of data while enforcing randomized feature selection at every split (random subspace method), which decorrelates the trees and boosts generalization.
- XGBoost (Extreme Gradient Boosting): An optimized gradient boosting framework that improves training speed and accuracy by using second-order Taylor expansion gradients and Hessians of the loss function, built-in L1 and L2 regularization, parallelized tree building, and sparsity-aware split finding for missing values.

### Support Vector Machines (SVM) and the Kernel Trick
A Support Vector Machine finds the optimal separating hyperplane that maximizes the geometric margin between different classes, with the decision boundary defined by critical boundary data points called support vectors. When data is not linearly separable in low-dimensional space, the Kernel Trick implicitly maps input features into a higher-dimensional space using kernel functions (such as Polynomial or Radial Basis Function kernels) where the classes become linearly separable, computing dot products in the high-dimensional space without explicitly calculating the transformed coordinates.

### K-Nearest Neighbors (KNN) and Naive Bayes
- K-Nearest Neighbors (KNN): A non-parametric, instance-based lazy learning algorithm that classifies an unlabeled data point by finding the K closest training points in feature space using distance metrics like Euclidean distance and taking a majority vote. KNN requires no training phase, but has high inference latency in O(N) time and suffers from the curse of dimensionality.
- Naive Bayes: A probabilistic classifier based on Bayes' Theorem that computes posterior class probabilities. It is called naive because it relies on the conditional independence assumption, assuming that all input features are completely independent of each other given the class label.

---

## 4. Unsupervised Learning, Clustering, and Dimensionality Reduction

### K-Means Clustering and the Elbow Method
K-Means is an iterative unsupervised clustering algorithm that partitions data into K distinct clusters:
1. Initialize K cluster centroids randomly (typically using K-Means++ smart seeding).
2. Assignment Step: Assign each data point to its nearest centroid based on squared Euclidean distance.
3. Update Step: Recompute each centroid as the mean coordinate vector of all data points assigned to that cluster.
4. Repeat assignment and update steps until centroid locations converge.
The optimal number of clusters K is chosen using the Elbow Method by plotting the Within-Cluster Sum of Squares (WCSS) against various values of K and identifying the inflection point where adding more clusters yields diminishing returns, or by evaluating the Silhouette Score.

### DBSCAN Clustering
DBSCAN (Density-Based Spatial Clustering of Applications with Noise) groups together data points that are closely packed in regions of high density, defined by two parameters: epsilon (the maximum radius neighborhood) and minPts (the minimum number of points required within that radius). Unlike K-Means, DBSCAN does not require specifying K in advance, can discover arbitrarily shaped clusters, and automatically detects and flags outliers as noise.

### Principal Component Analysis (PCA) and the Curse of Dimensionality
- Principal Component Analysis (PCA): An unsupervised linear dimensionality reduction technique that projects high-dimensional data onto a lower-dimensional orthogonal subspace of principal components—computed via eigenvectors and eigenvalues of the data covariance matrix or Singular Value Decomposition (SVD)—that capture the maximum variance in the dataset.
- Curse of Dimensionality: Refers to various phenomena that arise when analyzing data in high-dimensional spaces, where data becomes extremely sparse, distance metrics lose discriminative power because all points become roughly equidistant from one another, and models require exponentially more training samples to avoid severe overfitting.

---

## 5. Neural Networks, Deep Learning, and Architectures

### Activation Functions and Backpropagation
- Activation Functions: Functions such as ReLU, Sigmoid, Tanh, and GELU that introduce non-linearity into neural network layers, allowing networks to learn complex non-linear mappings. Without non-linear activation functions, a deep neural network collapses mathematically into a single linear transformation.
- Backpropagation: The core algorithm used to train neural networks by computing the gradient of the loss function with respect to every weight parameter in the network, applying the calculus chain rule backward from the output layer to the input layer to enable gradient descent updates.

### Vanishing and Exploding Gradients
During backpropagation in deep neural networks, repeated multiplication of gradients via the chain rule can cause gradients to shrink exponentially toward zero (the vanishing gradient problem, stalling learning in early layers) or grow exponentially large (the exploding gradient problem, causing unstable weight updates and NaN values). These issues are mitigated using ReLU activation functions, residual skip connections, proper weight initialization (such as He or Xavier), batch normalization, and gradient clipping.

### Batch Normalization and Regularization Techniques
- Batch Normalization: Normalizes layer inputs across each mini-batch to have zero mean and unit variance, followed by learnable scale and shift parameters, which stabilizes training dynamics, allows higher learning rates, and reduces sensitivity to weight initialization.
- Dropout: A regularization technique that randomly zeros out a fraction p of neuron activations during each training step to prevent complex co-adaptations among neurons, simulating an ensemble of exponential sub-networks. Dropout is disabled during inference, where activations are scaled appropriately.

### CNNs, ResNets, and Transfer Learning
- Convolutional Neural Networks (CNNs): Neural networks specialized for spatial grid data like images, utilizing learnable convolutional filters, local receptive fields, parameter sharing, and pooling layers to achieve translation-invariant feature hierarchies.
- Residual Networks (ResNets): Introduce residual skip connections that add the input of a block directly to its output, expressed as F(x) + x, creating an identity shortcut path that allows gradients to flow unimpeded through dozens or hundreds of layers, solving the degradation problem in ultra-deep networks.
- Transfer Learning & Fine-Tuning: Reuses a model pre-trained on a massive general dataset as the starting foundation for a new target task, freezing early feature-extraction layers and fine-tuning later task-specific layers with a small learning rate.

### Generative Models: Autoencoders, VAEs, GANs, and Diffusion Models
- Autoencoders: Unsupervised neural networks that compress high-dimensional input into a low-dimensional bottleneck representation via an encoder and reconstruct the input back via a decoder using reconstruction loss.
- Variational Autoencoders (VAE): Generative probabilistic models that map inputs to a continuous latent distribution regularized by KL divergence, allowing random sampling from latent space to generate novel data.
- Generative Adversarial Networks (GANs): Consist of a Generator network that creates synthetic data from noise and a Discriminator network that tries to distinguish real data from fake data, trained simultaneously in a zero-sum minimax game.
- Diffusion Models: Generative models that operate by taking data and gradually destroying it by adding Gaussian noise over many forward timesteps, and then training a neural network to learn the reverse denoising process to iteratively generate pristine data samples from pure noise.

---

## 6. Reinforcement Learning, MLOps, and Advanced AI Concepts

### Reinforcement Learning and Q-Learning
Reinforcement Learning models sequential decision-making as a Markov Decision Process (MDP) defined by States (S), Actions (A), Transition Probabilities, and Rewards (R), where an agent learns an optimal policy by balancing exploration and exploitation (using strategies like epsilon-greedy). Q-Learning is a model-free off-policy algorithm that learns the optimal action-value function Q(s, a) iteratively using the Bellman equation. Deep Q-Networks (DQN) extend this by using deep neural networks combined with Experience Replay buffers and Target Networks to stabilize training.

### Data Drift and Concept Drift
- Data Drift (Covariate Shift): Occurs when the statistical distribution of input feature data P(X) changes over time between training and production deployment, even if the underlying mapping function remains valid.
- Concept Drift: Occurs when the underlying statistical relationship between input features and target outputs P(Y|X) changes over time, requiring continuous model monitoring and periodic retraining.

### Model Quantization and Knowledge Distillation
- Quantization: Compresses model size and accelerates hardware inference by reducing the numerical precision of weights and activations from 32-bit floating point (FP32) down to lower bit-widths like 8-bit integers (INT8) or 4-bit integers (INT4), using Post-Training Quantization (PTQ) or Quantization-Aware Training (QAT).
- Knowledge Distillation: A model compression technique where a smaller, efficient student model is trained to mimic the soft probability distribution logits produced by a large, high-performing teacher model.