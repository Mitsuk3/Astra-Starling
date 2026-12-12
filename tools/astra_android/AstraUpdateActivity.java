package io.github.juanluci.starling;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.widget.Toast;
import java.io.*;
import java.net.*;
import java.security.*;
import java.util.*;

/** Foreground, user-authorized update with hash and signing identity verification. */
public final class AstraUpdateActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        new AlertDialog.Builder(this).setTitle("Atualizar Astra Starling")
            .setMessage("Baixar a versão publicada com JoJo integrado? O Android pedirá confirmação da instalação.")
            .setNegativeButton("Cancelar",(d,w)->finish()).setPositiveButton("Baixar",(d,w)->download()).setOnCancelListener(d->finish()).show();
    }
    @SuppressWarnings("deprecation")
    private void download() {
        ProgressDialog dialog=new ProgressDialog(this);
        dialog.setMessage("Baixando e verificando atualização…"); dialog.setCancelable(false); dialog.show();
        new Thread(()->{
            File part=null;
            try {
                AstraUpdateJob.Release r=AstraUpdateJob.latest(this);
                if(r==null) throw new IOException("Nenhuma atualização compatível disponível.");
                File dir=new File(getFilesDir(),"updates");
                if(!dir.isDirectory()&&!dir.mkdirs()) throw new IOException("Sem pasta de atualização");
                part=File.createTempFile("astra-", ".part",dir);
                if(dir.getUsableSpace()<r.size+32L*1024*1024) throw new IOException("Espaço insuficiente");
                MessageDigest digest=MessageDigest.getInstance("SHA-256");
                HttpURLConnection h=AstraUpdateJob.open(r.url);
                try {
                    if(h.getResponseCode()!=200) throw new IOException("Falha no download");
                    long total=0;
                    try(InputStream in=h.getInputStream(); FileOutputStream out=new FileOutputStream(part)) {
                        byte[] buf=new byte[65536];int n;
                        while((n=in.read(buf))!=-1){total+=n;if(total>r.size)throw new IOException("Tamanho divergente");digest.update(buf,0,n);out.write(buf,0,n);}
                        out.getFD().sync();
                    }
                    if(total!=r.size) throw new IOException("Download incompleto");
                } finally {h.disconnect();}
                StringBuilder hex=new StringBuilder();for(byte b:digest.digest())hex.append(String.format(Locale.ROOT,"%02x",b&255));
                if(!hex.toString().equalsIgnoreCase(r.digest))throw new IOException("SHA-256 divergente");
                PackageManager pm=getPackageManager();
                PackageInfo current=pm.getPackageInfo(getPackageName(),PackageManager.GET_SIGNATURES);
                PackageInfo candidate=pm.getPackageArchiveInfo(part.getAbsolutePath(),PackageManager.GET_SIGNATURES);
                if(candidate==null||!getPackageName().equals(candidate.packageName)||candidate.versionCode!=r.version
                    ||current.signatures==null||candidate.signatures==null||!new HashSet<>(Arrays.asList(current.signatures)).equals(new HashSet<>(Arrays.asList(candidate.signatures))))
                    throw new IOException("Assinatura, pacote ou versão incompatível. Não desinstale o jogo sem backup.");
                File apk=new File(dir,"astra-"+r.version+".apk");
                if(!part.renameTo(apk))throw new IOException("Não foi possível salvar o APK");
                runOnUiThread(()->{dialog.dismiss();try{
                    Intent intent=new Intent(Intent.ACTION_VIEW).setDataAndType(UpdateProvider.uri(getPackageName(),apk.getName()),UpdateProvider.TYPE);
                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(intent);
                }catch(Exception e){Toast.makeText(this,"Instalador indisponível: "+e.getMessage(),Toast.LENGTH_LONG).show();}finish();});
            }catch(Exception e){if(part!=null)part.delete();runOnUiThread(()->{dialog.dismiss();new AlertDialog.Builder(this).setTitle("Atualização não instalada").setMessage(e.getMessage()).setPositiveButton("OK",(d,w)->finish()).show();});}
        },"astra-update-download").start();
    }
}
