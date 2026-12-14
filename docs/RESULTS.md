# AgriScout.Zm model results

## Model versions

| Version | Status | Weights |
|---|---|---|
| v7 | Latest model, retrained with outdoor photos | **v7 weights are not published.** |
| v6 | Model in this repo (`models/plant_model.onnx`) | Published |

The results below are for v7 unless marked as v6.

## Model

- **Architecture:** MobileNetV2, fine-tuned with transfer learning in PyTorch (Google Colab, T4 GPU)
- **Deployment:** exported to ONNX and run offline with OpenCV `cv2.dnn`
- **Input:** one photo from the robot's camera
- **Output:** one of five classes, with a confidence score. Below 60% confidence the app shows "Not sure" instead of a label.

## Classes and training data

Classes: background (no produce), pepper_fresh, pepper_spoiled, tomato_fresh, tomato_spoiled.

v7 was trained on about **11,165 photos** taken and labelled by the team, including about
**2,000 outdoor photos** (grass, sunlight). The training photos are not published.

### v6 (published model)

| Class | Training photos |
|---|---|
| background (no produce) | 2,835 |
| pepper_fresh | 2,586 |
| pepper_spoiled | 633 |
| tomato_fresh | 1,771 |
| tomato_spoiled | 1,333 |
| **Total** | **9,158** |

All v6 photos were taken by the team with the robot's own camera, against our demo backdrop and lamp.

## Test results

| Test set | v7 result |
|---|---|
| Held-out indoor test set (never used in training) | **98.7% (515/522)** |
| Separate outdoor test set | **89% (134/150)** |

Version 6 (the published model) scored 98.9% on the same indoor test set, but outdoors it was
often confidently wrong on spoiled tomatoes.

## How we improved the model

We trained and compared seven model versions. After each version we read the confusion matrix
(which classes get mixed up), took targeted new photos of the weak classes, and retrained.
For example, a shrivelled tomato was being mistaken for a spoiled pepper, so we added
~350 more spoiled-tomato photos covering shrivelled, soft and mouldy fruit from all sides.

## Limitations

- Tested indoors and on a garden lawn, not yet on a working farm.
- Only two crops so far: tomatoes and peppers.
- Seen in v6: some background photos were classified as fresh tomato. Not yet re-checked for v7.

## Reproduce

```powershell
.venv\Scripts\python -m scout.evaluate --model models\plant_model.onnx --save eval.txt testset
```
