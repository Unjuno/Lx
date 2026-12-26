// Requires official native implementation at final link; no stub/fallback.
#include "lightgbm-dense-native-closure.hpp"
namespace lx_lightgbm_dense {
const NativeApi& native_api() {
  static const NativeApi linked = {
    &::LGBM_GetLastError,
    &::LGBM_RegisterLogCallback,
    &::LGBM_DumpParamAliases,
    &::LGBM_DatasetCreateFromMat,
    &::LGBM_DatasetSetField,
    &::LGBM_DatasetGetField,
    &::LGBM_DatasetGetNumFeature,
    &::LGBM_DatasetGetFeatureNames,
    &::LGBM_DatasetFree,
    &::LGBM_BoosterCreate,
    &::LGBM_BoosterGetNumClasses,
    &::LGBM_BoosterGetEvalCounts,
    &::LGBM_BoosterGetEvalNames,
    &::LGBM_BoosterUpdateOneIter,
    &::LGBM_BoosterSaveModelToString,
    &::LGBM_BoosterFree,
    &::LGBM_BoosterLoadModelFromString,
    &::LGBM_BoosterGetCurrentIteration,
    &::LGBM_BoosterCalcNumPredict,
    &::LGBM_BoosterPredictForMat,
  };
  return linked;
}
} // namespace lx_lightgbm_dense
