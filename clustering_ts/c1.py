import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform

# ===============================
# 1️⃣ Define clusters
# ===============================
clusters = {
    1: [1, 3],
    2: [2, 4]
}

clusters = {
    1: [1, 3, 8, 6, 10, 12],
    2: [2, 4, 5, 7, 9],
    3: [14, 11, 13],
}

# Infer N automatically: largest element across all clusters
N = max(elem for cluster in clusters.values() for elem in cluster)
M = 1000  # number of lists to generate
p_noise = 0.4  # probability to include an element from another cluster

# ===============================
# 2️⃣ Generate probabilistic lists
# ===============================
lists = []

for _ in range(M):
    L = np.zeros(N, dtype=int)

    # pick a cluster
    cluster_id = np.random.choice(list(clusters.keys()))
    cluster_elements = clusters[cluster_id]

    # include all elements of the cluster
    for elem in cluster_elements:
        L[elem - 1] = 1

    # add noise: small probability of including elements from other clusters
    for other_cluster_id, other_elements in clusters.items():
        if other_cluster_id != cluster_id:
            for elem in other_elements:
                if np.random.rand() < p_noise:
                    L[elem - 1] = 1

    lists.append(L.tolist())

print("Generated lists:")
for i, L in enumerate(lists):
    print(f"L{i + 1}: {L}")

# ===============================
# 3️⃣ Compute co-occurrence matrix
# ===============================
A = np.array(lists)  # shape M x N
C = A.T @ A  # shape N x N

# ===============================
# 4️⃣ Convert co-occurrence to distance
# ===============================
# Normalize by max co-occurrence to get similarity between 0 and 1
max_cooccurrence = np.max(C)
similarity = C / max_cooccurrence

# Distance: higher similarity -> smaller distance
distance_matrix = 1 - similarity

# Zero diagonal
np.fill_diagonal(distance_matrix, 0)

# Convert to condensed form for linkage
condensed_distance = squareform(distance_matrix)

# ===============================
# 5️⃣ Hierarchical clustering
# ===============================
Z = linkage(condensed_distance, method='average')

# Choose threshold: elements with distance < t are in same cluster
# Can be tuned based on p_noise, e.g., t = 0.5
t = 0.5
cluster_labels = fcluster(Z, t, criterion='distance')

# ===============================
# 6️⃣ Convert to dict: cluster_id -> elements
# ===============================
element_clusters = {i + 1: cluster_labels[i] for i in range(N)}

cluster_dict = {}
for elem, clust in element_clusters.items():
    if clust not in cluster_dict:
        cluster_dict[clust] = []
    cluster_dict[clust].append(elem)

print("\nRecovered clusters (dict):")
print(cluster_dict)
