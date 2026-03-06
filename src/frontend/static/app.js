(function () {
  function get(id) { return document.getElementById(id); }

  document.addEventListener('DOMContentLoaded', function () {
    var btnCaptcha = get('btnCaptcha'), btnSendSms = get('btnSendSms'), btnRegister = get('btnRegister');

    if (btnCaptcha) {
      btnCaptcha.addEventListener('click', function () {
        var img = get('captchaImg'), keyEl = get('captchaKey'), hint = get('captchaResult');
        if (hint) hint.textContent = '';
        fetch('/captcha').then(function (r) {
          keyEl.value = r.headers.get('X-Captcha-Key') || '';
          return r.blob();
        }).then(function (blob) {
          img.src = URL.createObjectURL(blob);
        }).catch(function () {
          if (hint) hint.textContent = '获取失败';
        });
      });
    }
    if (btnSendSms) {
      btnSendSms.addEventListener('click', function () {
        var out = get('smsResult');
        out.value = '发送中...';
        var body = {
          phone: get('smsPhone').value,
          username: get('smsUsername').value,
          captcha_key: get('captchaKey').value,
          captcha_value: get('captchaValue').value
        };
        fetch('/sms/send', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body)
        }).then(function (r) {
          return r.json().then(function (data) {
            out.value = data.ok ? '成功' : (data.detail || '失败');
          }).catch(function () { out.value = r.ok ? '成功' : '失败'; });
        }).catch(function () { out.value = '请求失败'; });
      });
    }
    if (btnRegister) {
      btnRegister.addEventListener('click', function () {
        var out = get('registerResult');
        out.value = '提交中...';
        var body = {
          phone: get('regPhone').value,
          username: get('regUsername').value,
          password: get('regPassword').value,
          sms_code: get('regSmsCode').value
        };
        fetch('/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body)
        }).then(function (r) {
          return r.json().then(function (data) {
            out.value = data.ok ? '成功' : (data.detail || '失败');
          }).catch(function () { out.value = r.ok ? '成功' : '失败'; });
        }).catch(function () { out.value = '请求失败'; });
      });
    }
  });
})();
