package requests

import io.gatling.core.Predef._
import io.gatling.http.Predef._
import io.gatling.http.request.builder.HttpRequestBuilder

object OrdersRequests {

  val getOrdersListRequest: HttpRequestBuilder = http("GET /orders/list")
    .get("/orders/list")
    .header("Accept","*/*")
    .check(status.is(404))

  val getOrderStatusIdRequest: HttpRequestBuilder = http("GET /order/status/{id}")
    .get("/order/status/1")
    .header("Accept","*/*")
    .check(status.is(999))

}
