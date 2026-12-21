typedef unsigned int sample_count;
typedef struct Observation {
    double readings[4];
    sample_count n;
} Observation;

double total(const Observation *row) {
    double result = 0.0;
    for (sample_count i = 0; i < row->n; ++i) {
        result += row->readings[i];
    }
    return result;
}
