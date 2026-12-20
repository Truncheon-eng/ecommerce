Данная ветка репозитория содержит описание и демонстрацию проделанных этапов в рамках второй части курса "Безопасность высоконагруженных приложений".

Перед описанием реализованной части хотелось бы упомянуть пару важных моментов:
- данный проект разворачивался локально с использованием `minikube` (при использовании, например `kind` придется отдельно писать манифест с объектам типа cluster и т.д.)  и соотв. driver-а docker, в рамках которого одна node-а кластера была представлена в виде docker container-а; подробная команда с развертыванием кластера:
```shell
minikube start --driver=docker --cni=calico --cpus=4 --memory=4096
```
- отдельно для выполнения задания, связанного с TLS, генерировать сертификаты необходимо вручную (используемые сертификаты в окружение отображены в репозитории не будут):
```shell
openssl req -x509 -newkey rsa:2048 -nodes \
	-keyout ecommerce.key -out ecommerce.crt \ 
	-days 365 -subj "/CN=ecommerce.local" \
	-addext "subjectAltName=DNS:ecommerce.local"

cat ecommerce.crt ecommerce.key > ecommerce.pem # дальнейшее использование в HAProxy
sudo chmod 600 ecommerce.pem # так как приватный ключ
```
- для создание в рамках control-plane\/data node-ы своего собственного хранилища необходимо:
```shell
minikube mount --uid=<uid-haproxy-user> --gid=<gid-haproxy-group> -p minikube <host-directory>:<node-directory>
```
- в рамках многих из манифестов используется пара: `ImagePullPolicy: "IfNotPresent"`; большинство из образов (в частности образа для сервисов) - локальные, в удаленных репозиториях их не найти, поэтому предварительно для каждого сервиса необходимо выполнить следующую последовательность действий:
```shell
docker build -t <image-name>:<image-tag> <path-to-dockerfile>

minikube image load <image-name>:<image-tag> -p <minikube-profile>
```
- для проверки работоспособности данного проекта в `minikube` необходимо реализовать отдельный port-forwarding:
```shell
minikube service haproxy-nodeport -n shop --url
minikube service alert-nodeport -n monitoring --url
minikube service prometheus-nodeport -n monitoring --url
```
## Архитектурная схема развернутого окружения
Схема реализованного окружения:

![Архитектурная схема k8s](docs/screenshots/k8s-arch-result.png)

## Этап 4
В рамках данного этапа необходимо было реализовать сегментацию сетей микросервисов.

Для решения данной задачи было принято решение использовать объекты типа **NetworkPolicy**, в рамках которого можно разрешать или запрещать входной\/выходной трафик.

Все необходимые политики можно найти по следующей [ссылке](https://github.com/Truncheon-eng/ecommerce/tree/microservices-k8s/k8s/network-policies).

Главное, чтобы хотелось отметить:
- реализованные default-deny Ingress и Egress политики в рамках следующего [манифеста](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/network-policies/default-deny.yaml);
- реализованные [политики](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/network-policies/dns-np.yaml) для разрешения DNS запросов;

С помощью следующей команды создадим pod на основе образа `busybox`:
```shell
kubectl run -i -t busybox --image=busybox --restart=Never
```

Далее проверим работу DNS протокола, обратившись, например, к `web-headless-service` изнутри окружения:
![Работоспособность DNS](docs/screenshots/10-np-01.png)

После проверим, например, доступность по HTTP одного из pod-ов Deployment-а `web-deployment`(не должно сработать):
![Неработоспособность HTTP](docs/screenshots/10-np-02.png)


Для данного тестового сценария можно попытаться удалить default-deny Ingress и Egress политики с поомщью команды:
```shell
kubectl delete -f ./k8s/network-policies/default-deny.yaml
kubectl delete -f ./k8s/network-policies/web-np.yaml
kubectl delete -f ./k8s/network-policies/dns-np.yaml
```

И получим:

![Работоспособность HTTP](docs/screenshots/10-np-03.png)

## Этап 6
В рамках данного этапа необходимо было выполнить следующие три пункта:
- настроить несколько pod-ов (в данном случае в `k8s/web/web-deployment.yaml` кол-во подов было равно 3);
- настроить HA-proxy для балансировки запросов между pod-ми;
- настроить приложение для выполнения нагрузочного тестирования;

Пройдемся по каждому из пунктов.


### Пункт 1
В изначальной реализации микросервис `web` был представлен лишь в одном экземпляре.

Для возможности дальнейшей балансировки был выбран подход с описанием объекта типа `Deployment` , расположенного по следующей [ссылке](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/web/web-deployment.yaml).

Что хотелось бы отметить в рамках части конфигурации `k8s/web/web-deployment.yaml`:
- [наличие](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/web/web-deployment.yaml#L78) `livenessProbe` для проверки в рамках `k8s` доступности контейнера;
- [ограничение](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/web/web-deployment.yaml#L23) по запрашиваемым ресурсам;
- [использование](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/web/web-deployment.yaml#L85) подхода [Service mesh Sidecar-on-Sidecar](https://blog.kellybrazil.com/2020/01/29/microservice-security-design-patterns-for-kubernetes-part-5/) для реализации следующего пункта, связанного с настройкой WAF (modsecurity);

Отдельно для сервиса `web` был создан [headless-сервис](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/web/web-headless-service.yaml). Создание headless-сервиса было обусловлено тем, что в HAProxy можно реализовывать подход, в рамках которого информация о сервере для балансировки берётся из получаемых ресурсных записей типа A (подробнее [тут](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/proxying-essentials/dns-resolution/#dns-service-discovery)).

Перейдем к следующему пункту.
### Пункт 2
Вместо написания Ingress-манифеста (что оставляется для дальнейшей реализации) было принято решение создать отдельный [Deployment](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/haproxy/haproxy-deployment.yaml) для балансировщика.

Основные моменты:
- кол-во реплик: 1 (странно если было бы несколько балансировщиков);
- отдельно для `haproxy-deployment` был написан манифест с объектом Service типа `NodePort` (именно для него и проделывается portforwarding в самом начале данного README\.md);
- для `haproxy` были созданы статические [PVC](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/haproxy/haproxy-pvc.yaml) и [PV](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/haproxy/haproxy-pv.yaml) объекты, которые монтируют внутрь контейнера сертификаты (описано в начале README.md);
- в рамках `blocklist.lst` и `haproxy.cfg` может храниться устаревшая информация, для получения актуальной информации о haproxy необходимо обращаться к [ConfigMap-у](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml);

Касательно `haproxy.cfg`:
- [информацию](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L32) о DNS-сервере HAProxy получает из `/etc/resolv.conf`;
- [используется](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L36) только одно соединение - TLS на порту 8443 (для дальнейшей реализации остается возможность redirect-а на https схему посредством inline ACL);
- [дальнейшее](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L46) ограничение на `http_req_rate` реализовано именно в рамках HAProxy посредством sticky tables (подробнее [тут](https://www.haproxy.com/blog/four-examples-of-haproxy-rate-limiting));
- [используются](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L48) такие заголовки для reverse-proxy, как `Host`, `X-Forwarded-For`, `X-Forwarded-Proto` - для генерации нормальных ссылок путем использования `url_for` (в рамках реализации сервиса web обязательно было [использование](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/services/web/app/__init__.py#L12) middleware-и под названием ProxyFix);

### Пункт 3
В качестве приложения для нагрузочного тестирования был выбран `fortio`.

Описание deployment-а fortio содержится [тут](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/fortio/fortio-deployment.yaml).

Для проведения нагрузочного тестирования нужно предварительно убрать ratelimiting, описанный в `haproxy.conf`, а точнее в `config.yaml`.

Для проведения тестирования необходимо применить манифест `fortio.yaml` и использовать следующую команду:
```shell
kubectl exec deploy/fortio -c fortio -- \ 
	fortio load -https-insecure \ 
		-qps 500 \ 
		-t 1m \ 
		-c 50 
		https://haproxy-nodeport:8443/health
```

В конечном итоге получаем первую часть:
![Первая часть выведенного лога fortio](docs/screenshots/01-fortio-1.png)

и вторую часть:
![Вторая часть выведенного лога fortio](docs/screenshots/02-fortio-2.png)

В конечном итоге получаем среднее значение ответа на запрос равным **164,633ms**.

## Этап 7
В рамках данного этапа необходимо было выполнить следующие пункты:
- реализован RBAC;
- добавлен ACL (имеется возможность блокировки на основе IP-адресов);
- обработка трафика с помощью TLS;

### Пункт 1
В рамках данной реализации используются только две роли:
- `user` - выдается обычному пользователю при регистрации;
- `admin` - возможно получить только создав соотв. запись в PostgeSQL БД; возможно получение доступа к админ панели при успешном входе (в рамках данной реализации admin-панель доступна из вне, хотя в production такого делать нельзя - лучше даже отдельно либо на WAF-ах, либо через ACL балансировщика блокировать доступ из вне);

Важные компоненты RBAC доступа:
- [директория](https://github.com/Truncheon-eng/ecommerce/tree/microservices-k8s/services/web/app/auth) с реализованным blueprint-ом `auth`;
- [декоратор](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/services/web/app/auth/decorators.py) с реализованной логикой проверки роли;

### Пункт 2
[ACL](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L43) в HAProxy был добавлен с использованием одноименного параметра в конфигурации HAProxy под названием ACL:
```
acl ip_blocklist src -n -f /usr/local/etc/haproxy/blocklist.lst # specified special -n in case of domains in "blocklist.lst"
```

Для проверки необходимо:
- `minikube ip -p minikube` - чтобы получить IP-адреса node-ы (или через логи в stdout);
- изменить содержимое `blocklist.lst` в рамках [ConfigMap-а](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L60);

Обязательно после изменения необходимо:
```shell
kubectl apply -f ./k8s/config.yaml
kubectl rollout restart deployments/haproxy-deployment
```

После получаем:
![403 Forbidden в результате работы ACL](docs/screenshots/03-blocklist-3.png)

### Пункт 3
Последовательность действий для генерации SSL-сертификата была описана в самом начале.

Сам сертификат в HAProxy Deployment монтируется с использованием двух объектов [PVC](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/haproxy/haproxy-pvc.yaml) и [PV](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/haproxy/haproxy-pv.yaml) .

Так как сертификат самоподписанный, а корневой сертификат не был помещен в список корневых сертификатов, получаем различные сообщения и в браузере, и при использовании fortio.

## Этап 8
В рамках данного этапа необходимо было настроить WAF.

В качестве основного набора был выбран CRS предоставляемый в рамках следующего образа: `owasp/modsecurity-crs:nginx`.

В качестве теоретической базы для освоения CRS можно использовать:
- [Anomaly scoring](https://coreruleset.org/docs/2-how-crs-works/2-1-anomaly_scoring/) важное, что необходимо подчерпнуть:
	- наличие разделения на inbound и outbound score threshold (то есть анализ происходит как запросов, так и ответов);
	- наличие нескольких severity level (**critical**, **error**, **warning**, **notice**), для каждого из которых можно выставить "добавляемый" score при срабатывании правила;
	- использование подхода early blocking (в рамках которого блокировка может произойти на этапе обработки заголовков запросов);
- [Paranoia levels](https://coreruleset.org/docs/2-how-crs-works/2-2-paranoia_levels/) важно:
	- обычно, чем больше уровень паранои, тем больше ложных срабатываний;
	- в качестве процедуры проверки правил можно использовать следующий [подход](https://coreruleset.org/docs/2-how-crs-works/2-2-paranoia_levels/#moving-to-a-higher-paranoia-level) смысл, которого заключается в наличии двух категорий правил: 1 категория содержит в себе правила, которые находятся на нижнем уровне паранои (например PL равно 1), причем эти правила используются при подсчете скоринга; 2 категория - содержит в себе, правила, которые находятся уровнем выше (например PL равен 2), где правила не используется при подсчете скоринга. Смысл заключается в том, чтобы убрать (tune) ложные срабатывания и затем увеличить blocking PL на 1;

Важно отметить, что в рамках реализованного в HAProxy healthcheck-а было добавлено несколько дополнительных вещей (в противном случае были сработки modsecurity):
- обязательное добавление заголовка Host;
- обязательное добавление заголовка User-Agent;
- добавление заголовка Accept с указанием произвольного MIME-типа;

Подробнее о данном правиле [здесь](https://github.com/Truncheon-eng/ecommerce/blob/microservices-k8s/k8s/config.yaml#L56).

Перейдем к демонстрации работы WAF.

- SQL инъекция:
![Блокировка SQL инъекции](docs/screenshots/04-sqli-4.png)
- LFI обход:
![Блокировка LFI](docs/screenshots/05-lfi-5.png)
- XSS инъекция:
![Блокировка XSS](docs/screenshots/06-xss-6.png)

## Этап 9
В рамках данного этапа проекта необходимо было развернуть систему монитринга (точнее Prometheus и Grafana).

В качестве reference-а была взята данная [статья](https://savitojs.github.io/k8s-learn-by-doing/labs/observability/prometheus-grafana/).

Опишем основную последовательность действий:
- для начала необходимо было поменять кол-во выделенной RAM:
```shell
docker update --memory=8g <docker-container>
```
- далее необходимо было подтянуть уже готовый репозиторий под названием **prometheus-community** и на всякий случай обновить его, если он был заранее предустановлен:
```shell
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
```
- после необходимо было создать все k8s объекты, необходиме для получения метрик:
```shell
helm install monitoring prometheus-community/kube-prometheus-stack \
    --namespace monitoring \
    --create-namespace \
    --set grafana.adminPassword=<password> \
    --set prometheus.prometheusSpec.retention=2h \
    --kube-context=<name-of-profile>
```

В качестве PromQL запросов можно использовать запросы из следующего списка:
```yaml
# CPU usage per pod
rate(container_cpu_usage_seconds_total{namespace="monitoring"}[5m])

# Memory usage per pod
container_memory_working_set_bytes{namespace="monitoring"}

# Pod restart count
kube_pod_container_status_restarts_total{namespace="monitoring"}

# Number of running pods
count(kube_pod_status_phase{phase="Running"})
```

В качестве проверки можно запустить нагрузочное тестирование посредством использование `fortio` в конечном итоге из-за выбранного алгоритма балансировки (а именно ** roundrobin**) получим одинаковую картину использования CPU:
- нагрузочное тестирование:
![Результат нагрузочного тестирования с использованием fortio](docs/screenshots/07-fortio-1.png)

- результат, отображаемый в **grafana**:
![Результат отображения в grafana первого deployment-а](docs/screenshots/08-grafana-1.png)

![Результат отображения в grafana второго deployment-а](docs/screenshots/08-grafana-2.png)

![Результат отображения в grafana третьего deployment-а](docs/screenshots/08-grafana-3.png)

- получение временного ряда в **prometheus**:
![Получение временного ряда в prometheus](docs/screenshots/09-prometheus-1.png)
