package io.github.juanluci.starling;

import android.Manifest;
import android.app.*;
import android.app.job.*;
import android.content.*;
import android.content.pm.*;
import android.net.Uri;
import android.os.*;
import org.json.*;
import java.io.*;
import java.net.*;
import java.security.*;
import java.util.Arrays;

/** Checks only published Astra builds. No install without Android's confirmation. */
public final class AstraUpdateJob extends JobService {
    static final String CHANNEL = "astra_updates";
    static final String API = "https://api.github.com/repos/Mitsuk3/Astra-Starling/releases/latest";
    static final String APK = "Astra-Starling-JoJo-arm64-v8a.apk";
    static final int ID = 7301;
    static void schedule(Activity a) {
        NotificationManager nm = a.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Atualizações Astra", NotificationManager.IMPORTANCE_DEFAULT));
        JobScheduler js = a.getSystemService(JobScheduler.class);
        if (js.getPendingJob(ID) == null)
            js.schedule(new JobInfo.Builder(ID, new ComponentName(a, AstraUpdateJob.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPeriodic(6*60*60*1000L).build());
        if (Build.VERSION.SDK_INT >= 33 && a.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
            && !a.getPreferences(0).getBoolean("astra_notification_asked", false)) {
            a.getPreferences(0).edit().putBoolean("astra_notification_asked", true).apply();
            a.requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 7302);
        }
    }
    static final class Release {
        final int version; final String url, digest; final long size;
        Release(int v, String u, String d, long s) { version=v; url=u; digest=d; size=s; }
    }
    static int installed(Context c) throws Exception {
        return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionCode;
    }
    static HttpURLConnection open(String url) throws Exception {
        URL u = new URL(url);
        if (!"https".equals(u.getProtocol())) throw new IOException("HTTPS required");
        HttpURLConnection h = (HttpURLConnection) u.openConnection();
        h.setConnectTimeout(15000); h.setReadTimeout(30000);
        h.setRequestProperty("User-Agent", "Astra-Starling-Update");
        return h;
    }
    static Release latest(Context c) throws Exception {
        HttpURLConnection h = open(API);
        try {
            if (h.getResponseCode() == 404) return null;
            if (h.getResponseCode() != 200) throw new IOException("Release HTTP " + h.getResponseCode());
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            try (InputStream in = h.getInputStream()) {
                byte[] buf=new byte[8192]; int n;
                while((n=in.read(buf))!=-1) { if(b.size()+n>1048576) throw new IOException("Metadata too large"); b.write(buf,0,n); }
            }
            JSONObject j=new JSONObject(b.toString("UTF-8"));
            if(j.optBoolean("draft")||j.optBoolean("prerelease")) return null;
            String tag=j.getString("tag_name");
            if(!tag.matches("astra-[0-9]{1,9}")) return null;
            int v=Integer.parseInt(tag.substring(6));
            if(v<=installed(c)) return null;
            JSONArray assets=j.getJSONArray("assets");
            for(int i=0;i<assets.length();i++){
                JSONObject asset=assets.getJSONObject(i);
                if(!APK.equals(asset.getString("name"))) continue;
                String url=asset.getString("browser_download_url"), digest=asset.optString("digest");
                long size=asset.getLong("size");
                if(!url.equals("https://github.com/Mitsuk3/Astra-Starling/releases/download/"+tag+"/"+APK)
                    ||!digest.matches("sha256:[0-9a-fA-F]{64}")||size<=0||size>1500000000L) return null;
                return new Release(v,url,digest.substring(7),size);
            }
            return null;
        } finally { h.disconnect(); }
    }
    static synchronized void notifyAvailable(Context c, Release r) {
        NotificationManager nm=c.getSystemService(NotificationManager.class);
        SharedPreferences prefs=c.getSharedPreferences("astra_updates", Context.MODE_PRIVATE);
        if (!nm.areNotificationsEnabled() || prefs.getInt("announced",0)>=r.version) return;
        NotificationChannel channel=nm.getNotificationChannel(CHANNEL);
        if(channel==null || channel.getImportance()==NotificationManager.IMPORTANCE_NONE) return;
        Intent i=new Intent(c,AstraUpdateActivity.class);
        PendingIntent pi=PendingIntent.getActivity(c,ID,i,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
        nm.notify(ID,new Notification.Builder(c,CHANNEL).setSmallIcon(android.R.drawable.stat_sys_download_done)
            .setContentTitle("Astra Starling: atualização disponível")
            .setContentText("Nova versão compilada com JoJo integrado. Toque para atualizar.")
            .setContentIntent(pi).setOnlyAlertOnce(true).setAutoCancel(true).build());
        prefs.edit().putInt("announced",r.version).apply();
    }
    static void check(Context c) {
        try { Release r=latest(c); if(r!=null) notifyAvailable(c,r); }
        catch(Exception e) { android.util.Log.w("AstraUpdate","Check failed",e); }
    }
    @Override public boolean onStartJob(JobParameters p) {
        new Thread(()->{check(getApplicationContext());jobFinished(p,false);},"astra-release-check").start();
        return true;
    }
    @Override public boolean onStopJob(JobParameters p) { return true; }
}
