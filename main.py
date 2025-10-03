
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
import matplotlib.pyplot as plt

# Synthetic data generation
def generate_synthetic_data(num_sources=20, num_claims=50, claim_reliability_noise=0.1):
    """Generates synthetic data for news sources and claims."""
    sources = [f"Source_{i}" for i in range(num_sources)]
    claims = [f"Claim_{i}" for i in range(num_claims)]

    # Source reliability (ground truth)
    source_reliability = {source: np.random.uniform(0.2, 0.9) for source in sources} # Reliable sources have higher values

    # Claim veracity (ground truth - based on source reliability)
    claim_veracity = {}
    for claim in claims:
        supporting_sources = np.random.choice(sources, size=np.random.randint(1, 5), replace=False) # Each claim is supported by 1-4 sources
        veracity_score = np.mean([source_reliability[s] for s in supporting_sources]) + np.random.normal(0, claim_reliability_noise)
        claim_veracity[claim] = min(1.0, max(0.0, veracity_score)) # Clip between 0 and 1

    # Interactions: Source reporting claims
    interactions = []
    for source in sources:
        num_reported_claims = np.random.randint(1, num_claims // 2) # Each source reports a subset of claims
        reported_claims = np.random.choice(claims, size=num_reported_claims, replace=False)
        for claim in reported_claims:
            # Simulate source bias: more reliable sources are more likely to report true claims accurately
            reporting_accuracy = source_reliability[source] + np.random.normal(0, 0.1)
            reporting_accuracy = min(1.0, max(0.0, reporting_accuracy))
            reported_as_true = np.random.random() < reporting_accuracy # Whether the source reports the claim as true
            interactions.append({
                "source": source,
                "claim": claim,
                "reported_as_true": reported_as_true
            })

    return source_reliability, claim_veracity, interactions

# Graph construction and analysis
def build_credibility_graph(source_reliability, claim_veracity, interactions):
    """Builds a credibility graph from the data."""
    G = nx.DiGraph()

    # Add nodes (sources and claims)
    for source in source_reliability:
        G.add_node(source, type="source", reliability=source_reliability[source])
    for claim in claim_veracity:
        G.add_node(claim, type="claim", veracity=claim_veracity[claim])

    # Add edges (source -> claim) based on interactions
    for interaction in interactions:
        source = interaction["source"]
        claim = interaction["claim"]
        reported_as_true = interaction["reported_as_true"]
        G.add_edge(source, claim, reported_as_true=reported_as_true)

    return G

def calculate_claim_credibility(G):
    """Calculates claim credibility based on source reliability and reporting."""
    claim_credibility = {}
    for node, data in G.nodes(data=True):
        if data["type"] == "claim":
            supporting_sources = [source for source, target in G.in_edges(node) if G[source][target]["reported_as_true"]]
            opposing_sources = [source for source, target in G.in_edges(node) if not G[source][target]["reported_as_true"]]

            total_support = sum([G.nodes[s]["reliability"] for s in supporting_sources]) if supporting_sources else 0.0
            total_oppose = sum([G.nodes[s]["reliability"] for s in opposing_sources]) if opposing_sources else 0.0

            # Credibility score: weighted difference between supporting and opposing sources
            if (total_support + total_oppose) > 0:
                credibility = total_support / (total_support + total_oppose)
            else:
                credibility = 0.5 # Default value if no sources report on the claim

            claim_credibility[node] = credibility
            G.nodes[node]["calculated_credibility"] = credibility
    return claim_credibility

def train_and_evaluate_model(claim_credibility, claim_veracity):
    """Trains a logistic regression model to predict claim veracity."""
    # Prepare data for the model
    data = []
    labels = []
    for claim, credibility in claim_credibility.items():
        data.append([credibility])
        labels.append(1 if claim_veracity[claim] > 0.5 else 0) # True if veracity > 0.5, False otherwise

    X = np.array(data)
    y = np.array(labels)

    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train a logistic regression model
    model = LogisticRegression()
    model.fit(X_train, y_train)

    # Make predictions on the test set
    y_pred = model.predict(X_test)

    # Evaluate the model
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred)

    return accuracy, report

# Main execution
if __name__ == "__main__":
    # Generate synthetic data
    source_reliability, claim_veracity, interactions = generate_synthetic_data()

    # Build the credibility graph
    G = build_credibility_graph(source_reliability, claim_veracity, interactions)

    # Calculate claim credibility
    claim_credibility = calculate_claim_credibility(G)

    # Train and evaluate a model
    accuracy, report = train_and_evaluate_model(claim_credibility, claim_veracity)

    print("Accuracy:", accuracy)
    print("Classification Report:\n", report)

    # Example: Visualize the graph (optional - requires display)
    # pos = nx.spring_layout(G)  # Layout for better visualization
    # nx.draw(G, pos, with_labels=True, node_size=500, node_color=[
    #     "skyblue" if data["type"] == "source" else "lightgreen" for _, data in G.nodes(data=True)])
    # plt.title("Credibility Graph")
    # plt.show()