/* New fixed semantic candidate, not the historical Python source or stock API identity.
 * Calls the genuine XGBoost 3.0.2 C API; no bundled library, fake output or guest proof.
 */
#include <xgboost/c_api.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int checked(int rc, const char *name) {
    if (rc != 0) {
        const char *error = XGBGetLastError();
        fprintf(stderr, "%s: %.256s\n", name, error ? error : "(null)");
        return 0;
    }
    return 1;
}
static void log_message(const char *message) {
    if (message) fprintf(stderr, "%.1024s\n", message);
}
static int array_json(char *out, size_t cap, const double *p, int matrix) {
    int n;
    if (matrix)
        n = snprintf(out, cap,
             "{\"data\":[%" PRIuPTR ",false],\"shape\":[4,1],\"strides\":null,\"typestr\":\"<f8\",\"version\":3}",
             (uintptr_t)p);
    else
        n = snprintf(out, cap,
             "{\"data\":[%" PRIuPTR ",false],\"shape\":[4],\"strides\":null,\"typestr\":\"<f8\",\"version\":3}",
             (uintptr_t)p);
    return n > 0 && (size_t)n < cap;
}
static int run_case(const double y[4], int direction, float result[4]) {
    static const double x[4] = {0., 1., 2., 3.};
    static const char *params[][2] = {
        {"max_depth","2"}, {"eta","1"}, {"nthread","1"},
        {"objective","reg:squarederror"}, {"min_child_weight","0"},
        {"validate_parameters","true"}
    };
    char xjson[256], yjson[256];
    DMatrixHandle data = NULL;
    BoosterHandle booster = NULL;
    bst_ulong rows = 0, cols = 0, nlabels = 0, dims = 0;
    const bst_ulong *shape = NULL;
    const float *labels = NULL, *pred = NULL;
    int rounds = 0, ok = 0, i;
    if (!array_json(xjson, sizeof(xjson), x, 1) ||
        !array_json(yjson, sizeof(yjson), y, 0)) goto done;
    if (!checked(XGDMatrixCreateFromDense(xjson,
        "{\"missing\":NaN,\"nthread\":-1,\"data_split_mode\":0}", &data),
        "XGDMatrixCreateFromDense") || !data) goto done;
    if (!checked(XGDMatrixSetInfoFromInterface(data, "label", yjson),
        "XGDMatrixSetInfoFromInterface")) goto done;
    if (!checked(XGDMatrixNumRow(data, &rows), "XGDMatrixNumRow") ||
        !checked(XGDMatrixNumCol(data, &cols), "XGDMatrixNumCol") ||
        rows != 4 || cols != 1) goto done;
    if (!checked(XGDMatrixGetFloatInfo(data, "label", &nlabels, &labels),
        "XGDMatrixGetFloatInfo") || nlabels != 4 || !labels) goto done;
    for (i = 0; i < 4; ++i) if (labels[i] != (float)y[i]) goto done;
    if (!checked(XGBoosterCreate(&data, 1, &booster), "XGBoosterCreate") ||
        !booster) goto done;
    for (i = 0; i < (int)(sizeof(params)/sizeof(params[0])); ++i)
        if (!checked(XGBoosterSetParam(booster, params[i][0], params[i][1]),
            "XGBoosterSetParam")) goto done;
    for (i = 0; i < 5; ++i)
        if (!checked(XGBoosterUpdateOneIter(booster, i, data),
            "XGBoosterUpdateOneIter")) goto done;
    if (!checked(XGBoosterReset(booster), "XGBoosterReset") ||
        !checked(XGBoosterBoostedRounds(booster, &rounds),
            "XGBoosterBoostedRounds") || rounds != 5) goto done;
    if (!checked(XGBoosterPredictFromDMatrix(booster, data,
       "{\"type\":0,\"training\":false,\"iteration_begin\":0,\"iteration_end\":0,\"strict_shape\":false}",
       &shape, &dims, &pred), "XGBoosterPredictFromDMatrix") ||
       !shape || !pred || dims != 1 || shape[0] != 4) goto done;
    for (i = 0; i < 4; ++i) {
        result[i] = pred[i];
        if (!isfinite(result[i])) goto done;
    }
    if ((direction > 0 && !(result[0] < result[3])) ||
        (direction < 0 && !(result[0] > result[3]))) goto done;
    ok = 1;
done:
    if (booster && !checked(XGBoosterFree(booster), "XGBoosterFree")) ok = 0;
    if (data && !checked(XGDMatrixFree(data), "XGDMatrixFree")) ok = 0;
    return ok;
}
int main(void) {
    static const double original[4] = {0.,0.,1.,1.};
    static const double control[4] = {1.,1.,0.,0.};
    int major = 0, minor = 0, patch = 0;
    float a[4], b[4];
    uint32_t endian = 1;
    if (*(const unsigned char *)&endian != 1 || sizeof(double) != 8 ||
        sizeof(float) != 4) return 2;
    XGBoostVersion(&major, &minor, &patch);
    if (major != 3 || minor != 0 || patch != 2) return 2;
    if (!checked(XGBRegisterLogCallback(log_message), "XGBRegisterLogCallback"))
        return 2;
    if (!run_case(original, 1, a) || !run_case(control, -1, b)) return 2;
    printf("{\"version\":[%d,%d,%d],\"rounds_per_case\":5,\"original\":[%.9g,%.9g,%.9g,%.9g],\"control\":[%.9g,%.9g,%.9g,%.9g]}\n",
        major, minor, patch, a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3]);
    return 0;
}
