# QRShield: Explainable Malicious QR Code Screening

## Abstract

QRShield is a prototype that decodes a QR image locally, classifies its payload, and screens URL payloads with lexical URL features, a calibrated LightGBM classifier, and human-readable rules. Non-URL payloads receive format-specific checks, including UPI payment warnings, Wi-Fi security notes, and warnings about actions such as calling or composing messages. The bundled experiments report strong held-out performance on the available combined datasets, while cross-dataset experiments reveal a substantial source-generalisation gap. QRShield is intended as an educational/research prototype and does not certify a URL as safe.

## Motivation and related work

QR codes can conceal destinations from users until after scanning, and QR data may represent more than web URLs. Trad and Chehab study direct QR image/pixel classification and report an AUC of 0.9133 for their refined pixel model; this project reproduces a pixel-only baseline close to that figure and also analyzes decoded URLs. [Paper](https://arxiv.org/abs/2505.03451)

QRïS explores transparent structural features extracted from QR layouts, reporting accuracy up to 83.18% on its generated dataset. This motivates interpretable, reproducible features, though its dataset and protocol differ from QRShield's. [Paper](https://arxiv.org/abs/2510.17175)

Other work has applied deep image models to malicious QR detection, including an AlexNet/PCA/RNN pipeline. These results are not directly comparable because datasets, splits, labels, and evaluation metrics differ. [Alsulami et al.](https://www.techscience.com/CMES/v145n1/64345/html)

## Objectives

1. Decode a range of ordinary QR image captures without opening encoded destinations.
2. Distinguish URL and common non-URL payload types.
3. Explain URL risk with feature attributions and readable rule findings.
4. Measure both in-source performance and generalisation across data sources.
5. Provide an optional, bounded redirect inspection that is disabled by default.

## Methodology

### QR decoding and payload inspection

The decoder uses OpenCV and tries image variants such as grayscale, upscaling, contrast equalisation, sharpening, thresholding, inversion and padding. The payload layer distinguishes URLs, UPI, Wi-Fi, SMS, telephone, email, cryptocurrency, location, contact, calendar and risky schemes. It does not take follow-up actions.

### URL model and explainability

The URL feature extractor computes 67 lexical, structural and token indicators without network access. The bundled LightGBM binary classifier is isotonic-calibrated using the stored interpolation points. A noisy-OR combination of model probability and URL red-flag weight produces the displayed score. LightGBM's native contribution output ranks features that move the raw model score up or down; these contributions are not probabilities and do not explain the independent rule component.

The suspicious and high-risk cutoffs are 0.343 and 0.856, respectively, as stored in model metadata. They were selected using the project's available evaluation data and should be recalibrated on deployment-representative data.

### Data and experiments

The archive includes: D1, 9,718 de-duplicated URLs decoded from 9,987 QR matrices from the 2025 quishing paper; D2, a balanced 120,000-URL corpus; and D3, 20,000 recent phishing URLs used as a phishing-only recall check. The experimental script uses stratified 80/20 splits for D1 and D2. D3 has no benign examples, so it cannot estimate false-positive rate. A separate pixel baseline and URL/pixel fusion experiment are also included.

The robustness script evaluates three reserved-domain example payloads over four severities each for blur, additive noise, JPEG compression, and downscaling, comparing single-pass OpenCV decode with the preprocessing decoder. It is a small synthetic stress test, not a representative camera benchmark.

## Results

Results below are copied from the included `reports/metrics.json`; plots and predictions are in `reports/`.

| Evaluation | Result |
|---|---:|
| Final model, combined D1+D2 held-out test AUC | 0.9846 |
| Final model, combined held-out test F1 at 0.5 | 0.9353 |
| D1-only held-out AUC | 0.9688 |
| D1-only false-positive rate at 0.5 | 0.1388 |
| D2-only held-out AUC | 0.9859 |
| Recent phishing feed above suspicious cutoff | 93.23% |
| Recent phishing feed above high-risk cutoff | 75.05% |
| QR pixel-only replication AUC | 0.9134 |
| Fused URL + QR pixel AUC | 0.9836 |

The cross-dataset experiment trained on D2 and tested on D1 at AUC 0.9325 (FPR 0.2484 at 0.5); in the reverse direction AUC was 0.8109 (FPR 0.2087). These results show that the apparently strong combined score does not erase source-specific bias.

![Held-out ROC curves](../reports/roc_curves.png)

![Cross-dataset results](../reports/cross_dataset.png)

![Synthetic decoder robustness sweep](../reports/robustness.png)

## Limitations and ethics

The data sources are not a random sample of future QR usage, and the test splits share dataset-generation processes with training. D3 contains phishing-only examples. URL lexical patterns can overfit source-specific collection artifacts and do not inspect page content or destination behavior. QR image stress is synthetic and small. UPI/provider rules are incomplete and can be region-specific. A rule or model score cannot establish safety or malicious intent.

The included sanity check scored `https://google.com` below the suspicious threshold. The bare `https://www.wikipedia.org` scored 0.34337, just above the configured 0.343 cutoff, while a normal Wikipedia article URL scored lower risk. This illustrates threshold sensitivity near the decision boundary; no hand-tuning was applied to these two examples.

Redirect inspection is opt-in. It limits hops and time, only permits HTTP(S), blocks non-public resolved addresses, pins each request to a vetted address, and does not consume the response body. Network checks still make a request to an external site when enabled. Additional operational controls would be required before exposing this feature in a public service.

Demo images encode only reserved domains and fake payment/Wi-Fi content. Real-world deployment should add prospective evaluation, clearer confidence communication, accessibility testing, careful data governance, and monitoring for drift and false positives.

## Conclusion

QRShield combines QR decoding, payload-aware rules and an explainable URL model in a runnable Streamlit prototype. The included results support further study but also expose pronounced cross-source degradation. The most important next research step is evaluation on fresh, independently collected QR codes with benign samples and realistic capture conditions.
