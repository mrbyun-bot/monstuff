package com.mrbyun.monstuff;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.google.android.play.agesignals.AgeSignalsAccessRequest;
import com.google.android.play.agesignals.AgeSignalsManager;
import com.google.android.play.agesignals.AgeSignalsManagerFactory;
import com.google.android.play.agesignals.AgeSignalsRequest;
import com.google.android.play.agesignals.ApplicableAgeFeaturesRequest;
import com.google.android.play.agesignals.model.AgeSignalsStatus;
import com.google.android.play.agesignals.model.ApplicableAgeFeature;

/** 법으로 나이 확인이 필요한 지역에서만 플레이스토어가 알려 주는 나이대를 읽는다. 서버로 보내지 않는다. */
@CapacitorPlugin(name = "AgeRange")
public class AgeRangePlugin extends Plugin {
    private static void done(PluginCall call, boolean need, boolean known, boolean err, Integer lower, Integer upper) {
        JSObject o = new JSObject();
        o.put("need", need);
        o.put("known", known);
        if (err) o.put("err", true);
        if (lower != null) o.put("lower", lower.intValue());
        if (upper != null) o.put("upper", upper.intValue());
        call.resolve(o);
    }

    @PluginMethod
    public void check(PluginCall call) {
        try {
            final AgeSignalsManager m = AgeSignalsManagerFactory.create(getContext().getApplicationContext());
            m.getApplicableAgeFeatures(ApplicableAgeFeaturesRequest.builder().build())
                .addOnFailureListener(e -> done(call, false, false, true, null, null))
                .addOnSuccessListener(f -> {
                    if (!f.features().contains(ApplicableAgeFeature.MANDATORY_SHARING)) { done(call, false, false, false, null, null); return; }
                    m.requestAgeSignalsAccess(AgeSignalsAccessRequest.builder().setActivity(getActivity()).build())
                        .addOnFailureListener(e -> done(call, true, false, true, null, null))
                        .addOnSuccessListener(a -> {
                            Integer st = a.ageSignalsStatus();
                            if (st == null || st.intValue() != AgeSignalsStatus.SHARED) { done(call, true, false, false, null, null); return; }
                            m.checkAgeSignals(AgeSignalsRequest.builder().build())
                                .addOnFailureListener(e -> done(call, true, false, true, null, null))
                                .addOnSuccessListener(r -> done(call, true, true, false, r.ageLower(), r.ageUpper()));
                        });
                });
        } catch (Throwable t) {
            done(call, false, false, true, null, null);
        }
    }
}
