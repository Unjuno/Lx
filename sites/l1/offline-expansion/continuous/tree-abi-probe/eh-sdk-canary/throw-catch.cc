// Distinct ABI diagnostic: no LightGBM, model, or guest execution.
volatile int sample = 42;

[[gnu::noinline]] void raise_value(int value) {
    throw value;
}

int main() {
    try {
        raise_value(sample);
    } catch (int value) {
        return value == 42 ? 0 : 3;
    }
    return 2;
}
