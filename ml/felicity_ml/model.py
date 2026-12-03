"""The emotion CNN: three conv blocks and a small dense head (~1M parameters)."""
import keras
from keras import layers

from .data import EMOTIONS, SIZE

# Keras defaults BatchNormalization momentum to 0.99. With short runs (and the
# smoke tests) the moving statistics then never converge and the saved model
# predicts a single class for every input in inference mode. 0.9 converges ~10x
# faster and is a common choice for this kind of CNN.
BN_MOMENTUM = 0.9


def build_model(num_classes: int = len(EMOTIONS), learning_rate: float = 1e-3) -> keras.Model:
    inputs = keras.Input(shape=(SIZE, SIZE, 1), name="frame")
    x = inputs
    for filters in (32, 64, 128):
        x = layers.Conv2D(filters, 3, padding="same", activation="relu")(x)
        x = layers.BatchNormalization(momentum=BN_MOMENTUM)(x)
        x = layers.Conv2D(filters, 3, padding="same", activation="relu")(x)
        x = layers.BatchNormalization(momentum=BN_MOMENTUM)(x)
        x = layers.MaxPooling2D()(x)
        x = layers.Dropout(0.25)(x)
    x = layers.Flatten()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="emotion")(x)

    model = keras.Model(inputs, outputs, name="felicity_emotion_cnn")
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model
