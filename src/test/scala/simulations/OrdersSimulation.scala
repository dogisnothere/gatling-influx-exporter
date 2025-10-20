package simulations

import io.gatling.core.Predef._
import _root_.scenarios.OrdersScenario.CheckOrdersScenario
import io.gatling.http.Predef._
import io.gatling.http.protocol.HttpProtocolBuilder

import scala.concurrent.duration.DurationInt

class OrdersSimulation extends Simulation {
  val httpProtocol: HttpProtocolBuilder = http
    .baseUrl("https://testable.io/")

  setUp(
    CheckOrdersScenario().inject(
      constantUsersPerSec(2) during(5.minutes)
    ).protocols(httpProtocol)
  )
}
