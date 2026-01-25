

import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist, squareform

L = [
    [1, 0, 1, 0],
    [1, 0, 1, 0],
    [0, 1, 0, 1],
    [0, 1, 0, 1]
]

L = [
    [1, 0, 1, 0],
    [1, 0, 1, 0],
    [0, 1, 0, 1],
    [0, 1, 0, 1],
    [1, 1, 1, 0],  # some noise
]


def find_clusters(L):
    import numpy as np
    from scipy.cluster.hierarchy import linkage, fcluster
    from scipy.spatial.distance import squareform

    # Example: generated lists

    A = np.array(L)  # shape (M, N)
    M, N = A.shape

    # Step 1: co-occurrence matrix
    C = A.T @ A

    # Step 2: convert to distance
    max_cooccurrence = np.max(C)
    distance_matrix = 1 - (C / max_cooccurrence)

    # Step 3: zero diagonal
    np.fill_diagonal(distance_matrix, 0)

    # Step 4: convert to condensed distance vector
    condensed_distance = squareform(distance_matrix)

    # Step 5: hierarchical clustering
    Z = linkage(condensed_distance, method='average')

    # Step 6: cut dendrogram to get clusters
    t = 0.5  # threshold, can tune
    clusters = fcluster(Z, t, criterion='distance')

    # Map elements to clusters
    element_clusters = {i + 1: clusters[i] for i in range(N)}

    print("Element clusters:")
    for elem, clust in element_clusters.items():
        print(f"Element {elem} -> Cluster {clust}")


    # Group elements by cluster
    cluster_dict = {}
    for elem, clust in element_clusters.items():
        if clust not in cluster_dict:
            cluster_dict[clust] = []
        cluster_dict[clust].append(elem)

    print("\nClusters as dict (cluster_id -> elements):")
    print(cluster_dict)


clusters = {
    1: [1, 3, 8, 6, 10, 12],
    2: [2, 4, 5, 7, 9],
    3: [8, 11, 13],
}

N = 13  # total number of elements
M = 1000  # number of lists to generate
p_noise = 0.0  # probability of including an element from another cluster

# Initialize empty list of lists
lists = []

for _ in range(M):
    L = np.zeros(N, dtype=int)

    # Pick a cluster to mostly include
    cluster_id = np.random.choice(list(clusters.keys()))
    cluster_elements = clusters[cluster_id]

    # Include all elements of the chosen cluster
    for elem in cluster_elements:
        L[elem - 1] = 1

    # Add some noise: include other elements with small probability
    for other_cluster_id, other_elements in clusters.items():
        if other_cluster_id != cluster_id:
            for elem in other_elements:
                if np.random.rand() < p_noise:
                    L[elem - 1] = 1

    lists.append(L.tolist())

# Show generated lists
print("Generated lists:")
for i, L in enumerate(lists):
    print(f"L{i + 1}: {L}")



find_clusters(lists)