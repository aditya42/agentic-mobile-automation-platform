package com.example.mobilequality;
import android.app.Activity;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.widget.*;

public class MainActivity extends Activity {
    private LinearLayout layout;
    private int count;
    @Override public void onCreate(Bundle state) { super.onCreate(state); login(); }
    private void page() {
        layout = new LinearLayout(this); layout.setOrientation(LinearLayout.VERTICAL);
        int p=(int)(24*getResources().getDisplayMetrics().density); layout.setPadding(p,p,p,p);
        setContentView(layout);
    }
    private TextView text(String s) { TextView t=new TextView(this);t.setText(s);t.setTextSize(22);layout.addView(t);return t; }
    private void button(String s, View.OnClickListener listener) { Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setOnClickListener(listener);layout.addView(b); }
    private EditText field(String label,int id,boolean password) { EditText e=new EditText(this);e.setId(id);e.setHint(label);e.setContentDescription(label);e.setSingleLine(true);e.setInputType(password ? InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD : InputType.TYPE_CLASS_TEXT);layout.addView(e);return e; }
    private void login() {
        page();text("Mobile Quality Demo");EditText user=field("Username",R.id.username,false);EditText pass=field("Password",R.id.password,true);
        TextView notice=text("");button("Sign in",v->{
            ((InputMethodManager)getSystemService(Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(v.getWindowToken(),0);
            String u=user.getText().toString(),p=pass.getText().toString();
            if(u.isEmpty()||p.isEmpty()) notice.setText("Enter username and password");
            else if(u.equals("demo")&&p.equals("demo123")) home();
            else notice.setText("Invalid credentials");
        });
    }
    private void home() { page();text("Welcome");button("Products",v->products()); }
    private void products() { page();text("Headphones");TextView cart=text("Cart: "+count);button("Add headphones",v->{count++;cart.setText("Cart: "+count);}); }
}
