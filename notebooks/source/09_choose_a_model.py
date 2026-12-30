%% text
# 9. Choose a model for each task

See figures 4 and 5 of the [working paper](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf). Some judges also compete. The following prices and scores are fictional. A choice is dominated if an alternative is cheaper with at least the same score.
%%
options = [(1, 60), (2, 55), (3, 70)]
frontier = [(cost, score) for cost, score in options if not any(c < cost and s >= score for c, s in options)]
assert frontier == [(1, 60), (3, 70)]
print(frontier)
